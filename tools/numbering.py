#!/usr/bin/env python3
"""تولید شماره حساب و شماره کارت Tikan از یک شناسهٔ یکتای غیرشخصی عضو.

استانداردهای به‌کاررفته:
    - ISO 7064 MOD 10 (Luhn): رقم کنترل هر دو شماره.
    - ISO/IEC 7812-1: ساختار ۱۶رقمی کارت شامل IIN شش‌رقمی ملی (`9910` + سطح)،
      ۹ رقم شناسهٔ فرد و ۱ رقم کنترل؛ رقم نخست `9` = تخصیص ملی (MII).
    - FIPS 180-4 (SHA-256): نگاشت قطعی و پایدار شناسهٔ عضو به سریال عددی،
      بدون نیاز به جدول شمارشگر جداگانه.

قوانین حریم خصوصی:
    ورودی این ابزار باید یک مرجع یکتا و غیرشخصی (opaque) باشد. کد ملی، شماره
    تلفن، نام و سایر داده‌های شناساگر شخصی نه وارد می‌شوند و نه در محاسبه نقش
    دارند؛ به‌ویژه کد ملی ۱۰ رقمی است و حتی پس از هش‌شدن در برابر بروت‌فورس
    و شمارش آسیب‌پذیر است، بنابراین صریحاً مسدود می‌شود.

نکتهٔ صدور:
    یکتایی نهایی (`UNIQUE`)، وضعیت فعال/غیرفعال و کنترل دسترسی را سرویس صدور
    سمت سرور تضمین می‌کند. رقم کنترل Luhn تنها خطای تایپی را می‌گیرد و احراز
    هویت نیست.

استفاده:
    python3 tools/numbering.py <member_id> [--tt 20] [--json]
    python3 tools/numbering.py --self-test

وابستگی: فقط کتابخانهٔ استاندارد پایتون ۳٫۷+
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections.abc import Callable

# پیشوند ملی ۴رقمی کارت؛ رقم نخست `9` مطابق MII در ISO/IEC 7812-1 به تخصیص
# ملی اختصاص دارد و با BINهای پرداخت بین‌المللی تداخل ندارد.
CARD_PREFIX = "9910"

# نام نمایشی سطوح عضویت/کارت؛ برای سطوح دیگر، نام عمومی «Tier <number>» ساخته می‌شود.
TIER_NAMES = {
    10: "Tikan Standard",
    20: "Tikan Plus",
    30: "Tikan Metal",
    40: "Tikan Black",
}

# قالب مجاز شناسهٔ عضو: رشتهٔ کوتاه شامل حروف لاتین، رقم، `_` یا `-`.
_MEMBER_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}")

# قالبِ صرفاً ۱۰رقمیِ عددی (مطابق کد ملی) که باید پیش از هر محاسبه رد شود.
_NATIONAL_ID_PATTERN = re.compile(r"\d{10}")


# ---------------------------------------------------------------------------
# رقم کنترل: ISO 7064 MOD 10 / Luhn
# ---------------------------------------------------------------------------
def luhn_check_digit(body: str) -> int:
    """رقم کنترل Luhn را برای بدنه‌ای با طول فرد محاسبه می‌کند.

    پردازش از راست به چپ است و هر دو رقم یک بار (از راست‌ترین رقم شروع‌شده)
    دوبرابر می‌شود؛ اگر حاصل بزرگ‌تر از ۹ بود، ۹ از آن کم می‌شود. برای بدنهٔ
    با طول فرد، این معادل دوبرابر کردن رقم‌های جایگاه فرد از چپ است:

        f(x) = 2x        اگر 2x <= 9
             = 2x - 9    اگر 2x >  9
        SUM  = f(b1)+b2 + f(b3)+b4 + ... + f(b(n-2))+b(n-1) + f(bn)
        K    = (10 - (SUM mod 10)) mod 10

    Args:
        body: رشتهٔ فقط‌رقمی و با طول فرد (۱۱ رقم برای حساب، ۱۵ رقم برای کارت).

    Returns:
        رقم کنترل تک‌رقمی در بازهٔ ۰ تا ۹.

    Raises:
        ValueError: اگر بدنه خالی باشد، طولش زوج باشد یا غیررقمی داشته باشد.
    """
    if not body or len(body) % 2 == 0 or not body.isdigit():
        raise ValueError("بدنه باید رشته‌ای فقط‌رقمی با طول فرد باشد")

    total = 0
    for index, char in enumerate(reversed(body)):
        digit = int(char)
        if index % 2 == 0:  # رقم‌های زوج از راست = فرد از چپ، دوبرابر می‌شوند
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return (10 - (total % 10)) % 10


def luhn_valid(number: str) -> bool:
    """اعتبارسنجی رقم کنترل Luhn برای یک شمارهٔ عددی را برمی‌گرداند.

    Args:
        number: رشتهٔ نامزد شماره (حداقل ۲ رقم).

    Returns:
        ``True`` اگر رقم آخر برابر رقم کنترل محاسبه‌شده برای بقیهٔ ارقام باشد؛
        در غیر این صورت ``False``.
    """
    return (len(number) >= 2 and number.isdigit()
            and luhn_check_digit(number[:-1]) == int(number[-1]))


# ---------------------------------------------------------------------------
# نگاشت قطعی شناسهٔ عضو به سریال (FIPS 180-4 / SHA-256)
# ---------------------------------------------------------------------------
def assert_opaque_member_id(member_id: str) -> None:
    """ورودی‌های شخصی یا نامعتبر را پیش از هرگونه محاسبه رد می‌کند.

    کد ملی صریحاً ممنوع است: قالب آن ۱۰ رقم عددی است، entropy بسیار پایینی
    دارد و حتی هش‌شدن آن اجازهٔ بازسازی/شمردن شماره‌ها را می‌دهد. تنها یک
    شناسهٔ داخلی یکتا و غیرشخصی پذیرفته می‌شود.

    Args:
        member_id: شناسهٔ یکتای عضو که به این ابزار داده می‌شود.

    Raises:
        ValueError: اگر ورودی خالی، بدقالب، یا ۱۰ رقم عددی (قالب کد ملی) باشد.
    """
    if not _MEMBER_ID_PATTERN.fullmatch(member_id):
        raise ValueError("شناسهٔ عضو باید ۱ تا ۶۴ کاراکتر از [A-Za-z0-9_-] باشد")
    if _NATIONAL_ID_PATTERN.fullmatch(member_id):
        raise ValueError("ورودی ۱۰رقمیِ عددی پذیرفته نمی‌شود؛ از کد ملی استفاده نکنید")


def derive_serial(member_id: str, namespace: str, modulus: int, *,
                  salt: str = "", attempt: int = 0) -> int:
    """سریال عددی پایدار را با SHA-256 از شناسهٔ عضو مشتق می‌کند.

    با ثابت ماندن ورودی‌ها، نتیجه همیشه یکسان است؛ بنابراین نگهداری شمارشگر
    لازم نیست. ``namespace`` کمک می‌کند تا شمارهٔ حساب و شمارهٔ کارت سریال
    یکسان نگیرند. ``attempt`` برای رفع برخورد در صورت تکرار سریال نزد دو عضو
    به‌کار می‌رود و نتیجه را قطعی نگه می‌دارد.

    Args:
        member_id: شناسهٔ یکتای غیرشخصی عضو.
        namespace: برچسب حوزهٔ مصرف، مثلاً ``"tikan:account"`` یا ``"tikan:card"``.
        modulus: اندازهٔ فضای سریال؛ سریال در بازهٔ ``1..modulus`` برگردانده می‌شود.
        salt: رشتهٔ محرمانهٔ اختیاری سمت سرور برای جلوگیری از بازسازی شماره‌ها
            توسط کسی که شناسهٔ عضو را می‌داند (پیش‌فرض ``""``).
        attempt: شمارهٔ تلاش برای رفع برخورد؛ باید غیرمنفی باشد (پیش‌فرض ``0``).

    Returns:
        عدد صحیحی در بازهٔ ``1..modulus``.

    Raises:
        ValueError: اگر شناسهٔ عضو نامعتبر/شخصی باشد، ``modulus`` مثبت نباشد
            یا ``attempt`` منفی باشد.
    """
    assert_opaque_member_id(member_id)
    if modulus < 1 or attempt < 0:
        raise ValueError("modulus باید مثبت و attempt باید غیرمنفی باشد")

    payload = f"{namespace}:{member_id}:{salt}:{attempt}".encode("utf-8")
    digest = int.from_bytes(hashlib.sha256(payload).digest(), "big")
    return digest % modulus + 1


# ---------------------------------------------------------------------------
# ۱) شماره حساب داخلی: TT BB SSSSSSS K  (۱۲ رقم)
# ---------------------------------------------------------------------------
def make_account(member_id: str, *, tt: int = 10, bb: int = 0,
                 salt: str = "", attempt: int = 0) -> str:
    """شماره حساب ۱۲رقمی عضو را مطابق قالب ``TT BB SSSSSSS K`` می‌سازد.

    بدنهٔ ۱۱رقمی از نوع عضویت (``TT``)، کد شعبه/منطقه (``BB``؛ ``00`` اگر
    استفاده نشود) و سریال ۷رقمی یکتای عضو (``SSSSSSS``) تشکیل می‌شود و رقم
    کنترل آن با Luhn تکمیل می‌گردد. این یک شناسهٔ داخلی است و استاندارد
    جهانیِ جداگانه‌ای برای چیدمانش وجود ندارد؛ فقط رقم کنترلش استاندارد است.

    Args:
        member_id: شناسهٔ یکتای غیرشخصی عضو.
        tt: نوع حساب/عضویت در بازهٔ ۰ تا ۹۹ (پیش‌فرض ``10``).
        bb: کد شعبه/منطقه در بازهٔ ۰ تا ۹۹ (پیش‌فرض ``0``).
        salt: نمک محرمانهٔ اختیاری برای ``derive_serial``.
        attempt: تلاش رفع برخورد سریال (پیش‌فرض ``0``).

    Returns:
        رشتهٔ ۱۲رقمی شماره حساب (مثال ساختگی: ``100000012342``).

    Raises:
        ValueError: اگر ``tt`` یا ``bb`` خارج از بازهٔ ۰..۹۹ باشند یا ورودی
            نامعتبر باشد.
    """
    if not (0 <= tt <= 99 and 0 <= bb <= 99):
        raise ValueError("TT و BB باید بین ۰ تا ۹۹ باشند")

    serial = derive_serial(member_id, "tikan:account", 9_999_999,
                           salt=salt, attempt=attempt)
    body = f"{tt:02d}{bb:02d}{serial:07d}"       # ۱۱ رقم
    return body + str(luhn_check_digit(body))    # ۱۲ رقم


def account_valid(number: str) -> bool:
    """اعتبارسنجی ساختاری شماره حساب ۱۲رقمی را انجام می‌دهد.

    Args:
        number: رشتهٔ شماره حساب برای بررسی.

    Returns:
        ``True`` اگر دقیقاً ۱۲ رقم باشد و رقم کنترل Luhn آن درست باشد.
    """
    return len(number) == 12 and luhn_valid(number)


# ---------------------------------------------------------------------------
# ۲) شماره کارت: PPPP TT NNNNNNNNN K  (۱۶ رقم)
# ---------------------------------------------------------------------------
def make_card(member_id: str, *, tier: int = 10, prefix: str = CARD_PREFIX,
              salt: str = "", attempt: int = 0) -> str:
    """شماره کارت ۱۶رقمی را مطابق ISO/IEC 7812-1 می‌سازد.

    چیدمان ``PPPP`` + ``TT`` + ``NNNNNNNNN`` + ``K`` دقیقاً معادل
    IIN شش‌رقمی + ۹ رقم شناسهٔ فرد + ۱ رقم کنترل Luhn است. یک حساب می‌تواند
    چند کارت داشته باشد؛ موجودی به حساب تعلق دارد، نه به کارت.

    Args:
        member_id: شناسهٔ یکتای غیرشخصی عضو.
        tier: سطح کارت در بازهٔ ۰ تا ۹۹ (پیش‌فرض ``10``)؛ دو رقم آخر IIN.
        prefix: پیشوند ۴رقمی ملی (پیش‌فرض ``"9910"``).
        salt: نمک محرمانهٔ اختیاری برای ``derive_serial``.
        attempt: تلاش رفع برخورد سریال (پیش‌فرض ``0``).

    Returns:
        رشتهٔ ۱۶رقمی پیوستهٔ شماره کارت (مثال ساختگی: ``9910100000000016``).

    Raises:
        ValueError: اگر ``tier`` خارج از ۰..۹۹ باشد، ``prefix`` ۴ رقم نباشد
            یا ورودی نامعتبر باشد.
    """
    if not (0 <= tier <= 99):
        raise ValueError("tier باید بین ۰ تا ۹۹ باشد")
    if len(prefix) != 4 or not prefix.isdigit():
        raise ValueError("پیشوند کارت باید ۴ رقم باشد")

    serial = derive_serial(member_id, "tikan:card", 999_999_999,
                           salt=salt, attempt=attempt)
    body = f"{prefix}{tier:02d}{serial:09d}"     # ۱۵ رقم
    return body + str(luhn_check_digit(body))    # ۱۶ رقم


def format_card(number: str) -> str:
    """شمارهٔ ۱۶رقمی کارت را برای نمایش به گروه‌های ``4-4-4-4`` تقسیم می‌کند.

    Args:
        number: رشتهٔ ۱۶رقمی پیوستهٔ شماره کارت.

    Returns:
        رشتهٔ نمایشی با سه فاصله، مثلاً ``"9910 1000 0000 0016"``.
    """
    return " ".join(number[i:i + 4] for i in range(0, 16, 4))


def card_valid(number: str) -> bool:
    """اعتبارسنجی ساختاری شماره کارت ۱۶رقمی را انجام می‌دهد.

    Args:
        number: رشتهٔ شماره کارت برای بررسی.

    Returns:
        ``True`` اگر دقیقاً ۱۶ رقم باشد و رقم کنترل Luhn آن درست باشد.
    """
    return len(number) == 16 and luhn_valid(number)


# ---------------------------------------------------------------------------
# تست‌های داخلی و گزارش
# ---------------------------------------------------------------------------
def run_self_tests() -> list[tuple[str, bool, str]]:
    """تمام تست‌های فرمول، قطعیت، اعتبارسنجی و حریم خصوصی را اجرا می‌کند.

    این تست‌ها تنها از توابع همین فایل استفاده می‌کنند و هیچ وابستگی خارجی
    یا دادهٔ واقعی ندارند؛ برای هر مورد نتیجهٔ ``(نام، موفقیت، توضیح)``
    برمی‌گردانند تا در گزارش نهایی نمایش داده شود.

    Returns:
        فهرست نتایج تست‌ها به ترتیب اجرا.
    """
    def require(*conditions: bool) -> None:
        """اگر هر یک از شرط‌ها نادرست باشد، ``AssertionError`` پرتاب می‌کند."""
        if not all(conditions):
            raise AssertionError("یکی از شرط‌های تست برقرار نیست")

    def expect_value_error(*funcs: Callable[[], object]) -> None:
        """تأیید می‌کند که تمام فراخوانی‌ها ``ValueError`` پرتاب می‌کنند."""
        for func in funcs:
            try:
                func()
            except ValueError:
                continue
            raise AssertionError("انتظار می‌رفت ValueError پرتاب شود")

    sample_id = "M-4q1x9k2m8p0"
    cases: list[tuple[str, Callable[[], None]]] = [
        ("Luhn حساب — مثال مستند", lambda: require(
            luhn_check_digit("10000001234") == 2,
            account_valid("100000012342"),
            not account_valid("100000012343"),
            )),
        ("Luhn کارت — مثال مستند", lambda: require(
            luhn_check_digit("991010000000001") == 6,
            card_valid("9910100000000016"),
            not card_valid("9910100000000017"),
            )),
        ("قالب نمایش ۴-۴-۴-۴", lambda: require(
            format_card("9910100000000016") == "9910 1000 0000 0016",
            )),
        ("قطعیت شماره حساب", lambda: require(
            make_account(sample_id, tt=10, bb=0)
            == make_account(sample_id, tt=10, bb=0),
            )),
        ("قطعیت شماره کارت", lambda: require(
            make_card(sample_id, tier=10) == make_card(sample_id, tier=10),
            )),
        ("طول و Luhn خروجی", lambda: require(
            len(make_account(sample_id)) == 12,
            account_valid(make_account(sample_id)),
            len(make_card(sample_id)) == 16,
            card_valid(make_card(sample_id)),
            )),
        ("تفکیک namespace / salt / attempt", lambda: require(
            derive_serial(sample_id, "tikan:account", 9_999_999)
            != derive_serial(sample_id, "tikan:card", 999_999_999),
            make_account(sample_id, attempt=1) != make_account(sample_id),
            make_account(sample_id, salt="server-secret") != make_account(sample_id),
            make_card(sample_id, salt="server-secret") != make_card(sample_id),
            )),
        ("مسدودسازی کد ملی ۱۰رقمی", lambda: expect_value_error(
            lambda: assert_opaque_member_id("0012345678"),
        )),
        ("رد شناسهٔ بدقالب", lambda: expect_value_error(
            lambda: assert_opaque_member_id("bad id"),
        )),
        ("رد پارامترهای خارج از بازه", lambda: expect_value_error(
            lambda: make_account(sample_id, tt=100),
            lambda: make_account(sample_id, bb=-1),
            lambda: make_card(sample_id, tier=100),
            lambda: make_card(sample_id, prefix="991"),
            lambda: derive_serial(sample_id, "x", 10, attempt=-1),
        )),
        ("رد بدنهٔ Luhn نامعتبر", lambda: expect_value_error(
            lambda: luhn_check_digit("1234"),
            lambda: luhn_check_digit("12a"),
        )),
    ]

    results: list[tuple[str, bool, str]] = []
    for name, case in cases:
        try:
            case()
            results.append((name, True, "موفق"))
        except (AssertionError, ValueError) as exc:
            results.append((name, False, str(exc) or "ناموفق"))
    return results


def print_self_test_report(results: list[tuple[str, bool, str]]) -> None:
    """گزارش کامل تست‌های داخلی را در قالب یک جدول خوانا چاپ می‌کند.

    Args:
        results: فهرست ``(نام، موفقیت، توضیح)`` حاصل از ``run_self_tests``.
    """
    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    status = "PASS" if passed == total else "FAIL"

    print("═" * 64)
    print("  Tikan · Self-Test Report")
    print("═" * 64)
    for index, (name, ok, detail) in enumerate(results, start=1):
        mark = "✓" if ok else "✗"
        suffix = "" if ok else f" — {detail}"
        print(f"  [{mark}] {index:02d}. {name}{suffix}")
    print("─" * 64)
    print(f"  وضعیت نهایی : {status}  ({passed}/{total} موفق)")
    print("═" * 64)


def print_generation_report(result: dict, args: argparse.Namespace,
                            passed: int, total: int) -> None:
    """گزارش زیبای شماره‌های تولیدشده و وضعیت اعتبارسنجی را چاپ می‌کند.

    Args:
        result: دیکشنری خروجی شامل شماره حساب، شماره کارت و پرچم‌های اعتبارسنجی.
        args: آرگومان‌های پردازش‌شدهٔ خط فرمان.
        passed: تعداد تست‌های داخلی موفق.
        total: تعداد کل تست‌های داخلی.
    """
    status = "PASS" if passed == total and result["account_valid"] and result["card_valid"] else "FAIL"
    salt_label = "تنظیم‌شده" if args.salt else "خالی"

    print("═" * 64)
    print("  Tikan · Account & Card Number Generator")
    print("═" * 64)
    print(f"  شناسهٔ عضو   : {result['member_id']}")
    print(f"  سطح          : {result['tier_name']} ({result['tier']})")
    print(f"  نوع / شعبه   : TT={args.tt:02d} · BB={args.bb:02d}")
    print(f"  تلاش / نمک   : attempt={args.attempt} · salt=({salt_label})")
    print("─" * 64)
    print(f"  شماره حساب   : {result['account_number']}")
    print("                 ۱۲ رقم · ISO 7064 MOD 10 (Luhn)")
    print(f"  شماره کارت   : {result['card_number_formatted']}")
    print(f"                 ۱۶ رقم · ISO/IEC 7812-1 · IIN {args.prefix}{result['tier']:02d}")
    print("─" * 64)
    print("  گزارش اعتبارسنجی")
    print(f"    {'✓' if result['account_valid'] else '✗'} Luhn شماره حساب       "
          f"{'معتبر' if result['account_valid'] else 'نامعتبر'}")
    print(f"    {'✓' if result['card_valid'] else '✗'} Luhn شماره کارت       "
          f"{'معتبر' if result['card_valid'] else 'نامعتبر'}")
    print(f"    {'✓' if passed == total else '✗'} تست‌های داخلی          {passed}/{total} موفق")
    print("    ✓ ورودی غیرشخصی         کد ملی / PII پذیرفته نشد")
    print("─" * 64)
    print(f"  وضعیت نهایی  : {status}  ·  prepared for server-side issuance")
    print("  توجه: Luhn احراز هویت نیست؛ یکتایی و دسترسی را سرویس صدور تضمین می‌کند.")
    print("═" * 64)


# ---------------------------------------------------------------------------
# رابط خط فرمان
# ---------------------------------------------------------------------------
def main() -> int:
    """ورودی‌های خط فرمان را پردازش و شماره‌ها یا گزارش تست‌ها را چاپ می‌کند.

    Returns:
        ``0`` در صورت موفقیت تمام چک‌ها، ``1`` در صورت خطای اعتبارسنجی یا تست.
    """
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "member_id", nargs="?",
        help="شناسهٔ یکتای غیرشخصی عضو (کد ملی و سایر داده‌های شخصی مجاز نیست)",
    )
    parser.add_argument("--tt", type=int, default=10,
                        help="نوع حساب/عضویت، ۰..۹۹ (پیش‌فرض: 10)")
    parser.add_argument("--bb", type=int, default=0,
                        help="کد شعبه/منطقه، ۰..۹۹ (پیش‌فرض: 0)")
    parser.add_argument("--tier", type=int,
                        help="سطح کارت، ۰..۹۹ (پیش‌فرض: برابر --tt)")
    parser.add_argument("--prefix", default=CARD_PREFIX,
                        help="پیشوند ۴رقمی ملی کارت (پیش‌فرض: 9910)")
    parser.add_argument("--salt", default="",
                        help="نمک محرمانهٔ اختیاری سمت سرور (پیش‌فرض: خالی)")
    parser.add_argument("--attempt", type=int, default=0,
                        help="تلاش بعدی در صورت برخورد سریال (پیش‌فرض: 0)")
    parser.add_argument("--json", action="store_true",
                        help="خروجی JSON برای مصرف سرویس یا مهاجرت")
    parser.add_argument("--self-test", action="store_true",
                        help="اجرای تست‌های داخلی و نمایش گزارش کامل")
    args = parser.parse_args()

    if not args.self_test and not args.member_id:
        parser.error("شناسهٔ عضو الزامی است (یا از --self-test استفاده کنید)")

    test_results = run_self_tests()
    passed = sum(1 for _, ok, _ in test_results if ok)
    total = len(test_results)

    if args.self_test:
        print_self_test_report(test_results)
        return 0 if passed == total else 1

    try:
        assert_opaque_member_id(args.member_id)
        tier = args.tt if args.tier is None else args.tier

        account = make_account(args.member_id, tt=args.tt, bb=args.bb,
                               salt=args.salt, attempt=args.attempt)
        card = make_card(args.member_id, tier=tier, prefix=args.prefix,
                         salt=args.salt, attempt=args.attempt)

        result = {
            "member_id": args.member_id,
            "tier": tier,
            "tier_name": TIER_NAMES.get(tier, f"Tier {tier}"),
            "account_number": account,
            "account_valid": account_valid(account),
            "card_number": card,
            "card_number_formatted": format_card(card),
            "card_valid": card_valid(card),
        }

        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print_generation_report(result, args, passed, total)
        return 0 if passed == total else 1
    except ValueError as exc:
        print(f"خطا: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
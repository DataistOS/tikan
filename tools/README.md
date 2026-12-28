
# Tikan — Account & Card Numbering Specification

Status: Active
Scope: Internal Tikan membership accounts and customer cards (non-payment instruments).
Reference implementation: `tikan/tools/numbering.py`

## 1. Principles

The algorithm is intentionally public. Security does **not** depend on hiding
the format or the checksum: `Luhn` detects typing mistakes only and is **not**
authentication. Issuance, uniqueness, status checks, and access control are
enforced exclusively by the private server-side issuer.

The input to number generation is an **opaque, non-personal member identifier**
that is unique and stable within the membership system. National ID, phone
number, full name, and other personally identifiable data are never used as
inputs. A national ID is a 10-digit, low-entropy value and remains enumerable
even after hashing, so it is explicitly rejected by the reference tool.

Numbers shown in this document are synthetic examples only.

## 2. Standards Used

| Component | Standard | Application |
|---|---|---|
| Check digit (account and card) | **ISO 7064 MOD 10** (Luhn) | 1 check digit appended to an 11-digit account body and a 15-digit card body |
| Card number layout | **ISO/IEC 7812-1** | 16-digit PAN-shaped identifier: 6-digit IIN + 9-digit individual identifier + 1-digit check digit |
| Prefix MII digit | **ISO/IEC 7812-1** | First digit `9` denotes national assignment; `9910` is not a payment BIN |
| Deterministic serial derivation | **FIPS 180-4 (SHA-256)** | Maps `(namespace, member_id, salt, attempt)` to a stable numeric serial |

The 12-digit account layout itself is an internal specification; only its
check digit is standardized. There is no universal standard for internal
loyalty/membership account numbers.

## 3. Account Number — 12 Digits

Format: `TT BB SSSSSSS K`

| Field | Width | Meaning |
|---|---|---|
| `TT` | 2 | Account / membership type, `00..99` (`10` Standard, `20` Plus, `30` Metal, `40` Black, `90` Test); optional, may be constant |
| `BB` | 2 | Region / branch code, `00..99` (`00` when unused) |
| `SSSSSSS` | 7 | Unique member serial, `0000001..9999999`, zero-padded |
| `K` | 1 | Luhn check digit over the 11-digit body |

Constraints: `TT`, `BB`, and `S` are integers with `0 <= TT <= 99`,
`0 <= BB <= 99`, and `1 <= S <= 9999999`. The serial must be unique in the
issuer data store. Serials are derived deterministically (see §5), not issued
from a visible sequential counter.

Numeric formula:

```python
Body    = (TT * 1_000_000_000) + (BB * 10_000_000) + S
Account = (Body * 10) + K

Luhn check digit over the 11 body digits b1..b11 (left to right), where odd positions from the left are doubled:

f(x) = 2x        if 2x <= 9
     = 2x - 9     if 2x >  9

SUM = f(b1)+b2 + f(b3)+b4 + f(b5)+b6 + f(b7)+b8 + f(b9)+b10 + f(b11)
K   = (10 - (SUM mod 10)) mod 10

Worked example — TT=10, BB=00, S=0001234:

Body = "10" + "00" + "0001234" = 10000001234
SUM  = 2+0 + 0+0 + 0+0 + 0+1 + 4+3 + 8 = 18
K    = (10 - (18 mod 10)) mod 10 = 2
Account = 100000012342
```

4. Card Number — 16 Digits

Format: PPPP TT NNNNNNNNN K (displayed in 4-4-4-4 groups)

Field	Width	Meaning
PPPP	4	National prefix 9910 (MII 9; not a payment BIN)
TT	2	Card tier, aligned with the display tier: 10 Standard, 20 Plus, 30 Metal, 40 Black
NNNNNNNNN	9	Unique card serial, 000000001..999999999
K	1	Luhn check digit over the 15-digit body

PPPP + TT forms the 6-digit IIN (991010 for Standard, 991020 for Plus, and so on), followed by 9 individual digits and 1 check digit, matching ISO/IEC 7812-1.

Worked example: 9910100000000016 → 9910 1000 0000 0016.

A single account may hold multiple cards (for example, a replacement card). balance belongs to the account, not to an individual card. The account number is not printed on the card and is not exposed by the viewer client.

5. Deterministic Serial Derivation

Both serials are derived with SHA-256 from the opaque member identifier, so the same member always receives the same numbers without maintaining a separate sequence table:

```bash
serial = int.from_bytes(SHA-256(f"{namespace}:{member_id}:{salt}:{attempt}"), "big")
serial = (serial % modulus) + 1
```


Target	namespace	modulus
Account (SSSSSSS)	tikan:account	9_999_999
Card (NNNNNNNNN)	tikan:card	999_999_999

- Distinct namespaces prevent account and card serials from colliding.
- salt is an optional server-side secret; when set, knowledge of the member identifier alone is not enough to reconstruct the numbers.
- attempt (0, 1, 2, …) provides deterministic collision resolution if a serial is already taken. Uniqueness must still be enforced with a UNIQUE constraint on account_number and card_number in the issuer store.

6. Validation Rules

Account number:

1. Exactly 12 ASCII digits.
2. Last digit equals the Luhn check digit of the first 11 digits.
3. Exists in the issuer store with an active/allowed status.

Card number:

1. Exactly 16 ASCII digits.
2. Last digit equals the Luhn check digit of the first 15 digits.
3. Exists in the issuer store with an active/allowed status.

A Luhn-valid number is only syntactically well-formed. It does not prove that the account or card exists, is active, or is authorized for a transaction.

7. Tikan Numbering Tool

Reference CLI for generating Tikan internal account and card numbers from an opaque, non-personal member identifier.

Specification: docs/numbering.md

Requirements

```bash
- Python 3.7+ (standard library only)
```

Usage
```bash
python3 tools/numbering.py --self-test
python3 tools/numbering.py <member_id> --tt 20
python3 tools/numbering.py <member_id> --tt 20 --json
```
<member_id> must be a unique, non-personal identifier matching [A-Za-z0-9_-]{1,64}. National ID (10 decimal digits) and other personal data are explicitly rejected.

Options

Option	Description
--tt	Account / membership type, 00..99 (default 10)
--bb	Region / branch code, 00..99 (default 0)
--tier	Card tier, 00..99 (defaults to --tt)
--prefix	4-digit national card prefix (default 9910)
--salt	Optional server-side secret for serial derivation
--attempt	Deterministic collision-resolution attempt (default 0)
--json	Machine-readable JSON output (no report text)
--self-test	Run the 11 built-in checks and print the full report

Self-tests and Report

--self-test verifies the Luhn worked examples, 4-4-4-4 formatting, determinism, namespace/salt/attempt separation, and rejection of national IDs and out-of-range inputs. It prints PASS (11/11) and exits with 0 on success.

Every normal run also executes the same checks internally and includes their summary in the final PASS / FAIL report.

Output Fields (--json)

member_id, tier, tier_name, account_number, account_valid, card_number, card_number_formatted, card_valid.

Notes

- Luhn is a check digit for typo detection, not authentication.
- Uniqueness (UNIQUE on account_number and card_number), status checks, and access control are enforced by the private server-side issuer.

سپس:
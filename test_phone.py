import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.services.phone import PhoneRules
R = PhoneRules()
cases = {
    "+919876543210": ("+919876543210", "India"), "919876543210": ("+919876543210", "India"),
    "09876543210": ("+919876543210", "India"), "9876543210": ("+919876543210", "India"),
    "98765 43210": ("+919876543210", "India"), "+91-98765-43210": ("+919876543210", "India"),
    "0091 98765 43210": ("+919876543210", "India"), "+8801712345678": ("+8801712345678", "Bangladesh"),
    "008801712345678": ("+8801712345678", "Bangladesh"), "8801712345678": ("+8801712345678", "Bangladesh"),
    "00971501234567": ("+971501234567", "UAE"), "971501234567": ("+971501234567", "UAE"),
    "+923001234567": ("+923001234567", "Pakistan"), "923001234567": ("+923001234567", "Pakistan"),
    "+9779812345678": ("+9779812345678", "Nepal"), "+12025550123": ("+12025550123", "USA/Canada"),
    "0331234567": ("0331234567", None), "100": ("100", None), "": ("", None),
}
bad = 0
for raw, (canon, country) in cases.items():
    c = R.canonical(raw); k = R.country_of(c)
    flag = "ok " if (c, k) == (canon, country) else "BAD"
    bad += flag == "BAD"
    print(f"{flag} {raw!r:22} -> {c!r:18} {k}")
assert R.same("+91 98765 43210", "09876543210") and not R.same("9876543210", "9876543211")
assert bad == 0
print("OK")

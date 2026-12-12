"""
Phone number handling for databases where numbers may or may not carry a
country code, and may contain spaces, dashes, brackets or a leading 0/00/+.

    canonical("098765 43210")    -> "+919876543210"   (default country 91)
    canonical("919876543210")    -> "+919876543210"
    canonical("00971501234567")  -> "+971501234567"
    canonical("+880 1712-345678")-> "+8801712345678"
    match_key("+91 98765 43210") -> "9876543210"      (last N digits, used for matching)
    country_of("+8801712345678") -> "Bangladesh"

Everything is offline. The dialing-code table below covers ITU country codes.
"""
from __future__ import annotations

import re
from typing import Optional

_NON_DIGIT = re.compile(r"\D+")

# ITU-T E.164 country calling codes (longest prefix wins). "1" and "7" are shared.
DIAL_CODES = {
    "1": "USA/Canada", "7": "Russia/Kazakhstan", "20": "Egypt", "27": "South Africa",
    "30": "Greece", "31": "Netherlands", "32": "Belgium", "33": "France", "34": "Spain",
    "36": "Hungary", "39": "Italy", "40": "Romania", "41": "Switzerland", "43": "Austria",
    "44": "United Kingdom", "45": "Denmark", "46": "Sweden", "47": "Norway", "48": "Poland",
    "49": "Germany", "51": "Peru", "52": "Mexico", "53": "Cuba", "54": "Argentina",
    "55": "Brazil", "56": "Chile", "57": "Colombia", "58": "Venezuela", "60": "Malaysia",
    "61": "Australia", "62": "Indonesia", "63": "Philippines", "64": "New Zealand",
    "65": "Singapore", "66": "Thailand", "81": "Japan", "82": "South Korea", "84": "Vietnam",
    "86": "China", "90": "Turkey", "91": "India", "92": "Pakistan", "93": "Afghanistan",
    "94": "Sri Lanka", "95": "Myanmar", "98": "Iran",
    "211": "South Sudan", "212": "Morocco", "213": "Algeria", "216": "Tunisia", "218": "Libya",
    "220": "Gambia", "221": "Senegal", "222": "Mauritania", "223": "Mali", "224": "Guinea",
    "225": "Ivory Coast", "226": "Burkina Faso", "227": "Niger", "228": "Togo", "229": "Benin",
    "230": "Mauritius", "231": "Liberia", "232": "Sierra Leone", "233": "Ghana",
    "234": "Nigeria", "235": "Chad", "236": "Central African Republic", "237": "Cameroon",
    "238": "Cape Verde", "239": "Sao Tome and Principe", "240": "Equatorial Guinea",
    "241": "Gabon", "242": "Congo", "243": "DR Congo", "244": "Angola", "245": "Guinea-Bissau",
    "248": "Seychelles", "249": "Sudan", "250": "Rwanda", "251": "Ethiopia", "252": "Somalia",
    "253": "Djibouti", "254": "Kenya", "255": "Tanzania", "256": "Uganda", "257": "Burundi",
    "258": "Mozambique", "260": "Zambia", "261": "Madagascar", "263": "Zimbabwe",
    "264": "Namibia", "265": "Malawi", "266": "Lesotho", "267": "Botswana", "268": "Eswatini",
    "269": "Comoros", "291": "Eritrea",
    "350": "Gibraltar", "351": "Portugal", "352": "Luxembourg", "353": "Ireland",
    "354": "Iceland", "355": "Albania", "356": "Malta", "357": "Cyprus", "358": "Finland",
    "359": "Bulgaria", "370": "Lithuania", "371": "Latvia", "372": "Estonia", "373": "Moldova",
    "374": "Armenia", "375": "Belarus", "376": "Andorra", "377": "Monaco", "378": "San Marino",
    "380": "Ukraine", "381": "Serbia", "382": "Montenegro", "383": "Kosovo", "385": "Croatia",
    "386": "Slovenia", "387": "Bosnia and Herzegovina", "389": "North Macedonia",
    "420": "Czech Republic", "421": "Slovakia", "423": "Liechtenstein",
    "501": "Belize", "502": "Guatemala", "503": "El Salvador", "504": "Honduras",
    "505": "Nicaragua", "506": "Costa Rica", "507": "Panama", "509": "Haiti",
    "591": "Bolivia", "592": "Guyana", "593": "Ecuador", "595": "Paraguay", "597": "Suriname",
    "598": "Uruguay",
    "670": "Timor-Leste", "673": "Brunei", "675": "Papua New Guinea", "679": "Fiji",
    "850": "North Korea", "852": "Hong Kong", "853": "Macau", "855": "Cambodia", "856": "Laos",
    "880": "Bangladesh", "886": "Taiwan",
    "960": "Maldives", "961": "Lebanon", "962": "Jordan", "963": "Syria", "964": "Iraq",
    "965": "Kuwait", "966": "Saudi Arabia", "967": "Yemen", "968": "Oman", "970": "Palestine",
    "971": "UAE", "972": "Israel", "973": "Bahrain", "974": "Qatar", "975": "Bhutan",
    "976": "Mongolia", "977": "Nepal", "992": "Tajikistan", "993": "Turkmenistan",
    "994": "Azerbaijan", "995": "Georgia", "996": "Kyrgyzstan", "998": "Uzbekistan",
    "870": "Inmarsat (satellite)", "881": "Global satellite (Iridium/Thuraya)",
    "882": "International networks",
}


class PhoneRules:
    """default_cc: country code assumed for numbers written without one.
    national_digits: length of a national number in that country (India: 10).
    local_prefixes: first digits of a bare national number that should get the
    default code (India mobiles start 6-9). Empty = any first digit."""

    def __init__(self, default_cc: str = "91", national_digits: int = 10,
                 local_prefixes: str = "6789", match_digits: int = 10):
        self.cc = str(default_cc)
        self.n = int(national_digits)
        self.local_prefixes = local_prefixes or ""
        self.match_digits = int(match_digits)

    @staticmethod
    def digits(raw) -> str:
        return _NON_DIGIT.sub("", str(raw or ""))

    def canonical(self, raw) -> str:
        """Best-effort international form '+<cc><number>'. Returns the bare
        digits when the country can't be told."""
        s = str(raw or "").strip()
        d = self.digits(s)
        if not d:
            return ""
        if s.startswith("+"):
            return "+" + d
        if d.startswith("00"):
            return "+" + d[2:]
        if len(d) == self.n + 1 and d.startswith("0"):          # 0 + national number
            return "+" + self.cc + d[1:]
        if len(d) == self.n:
            if not self.local_prefixes or d[0] in self.local_prefixes:
                return "+" + self.cc + d
            return d                                           # landline/unknown
        if len(d) == self.n + len(self.cc) and d.startswith(self.cc):
            return "+" + d
        if len(d) > self.n:                                    # assume it carries a code
            return "+" + d
        return d                                               # short code / partial

    def match_key(self, raw) -> str:
        """Digits used to compare two numbers written differently."""
        d = self.digits(raw)
        if d.startswith("0") and len(d) <= self.match_digits + 1:
            d = d.lstrip("0")
        return d[-self.match_digits:] if len(d) > self.match_digits else d

    def same(self, a, b) -> bool:
        ka, kb = self.match_key(a), self.match_key(b)
        return bool(ka) and ka == kb

    @staticmethod
    def country_of(canonical_no: str) -> Optional[str]:
        if not canonical_no or not canonical_no.startswith("+"):
            return None
        d = canonical_no[1:]
        for L in (3, 2, 1):
            name = DIAL_CODES.get(d[:L])
            if name:
                return name
        return None

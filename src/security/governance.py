import re
import jwt
import os
import datetime

SECRET_KEY = os.environ.get("JWT_SECRET", "fnb-enterprise-integration-key-2026")

class BankingSecurityGovernance:
    """
    Security & Regulatory Compliance Engine for FNB Integration Gateway.
    Implements API Governance, Data Privacy Protection (PII/IBAN Masking)
    and OAuth2/JWT Validation in compliance with Mozambican Financial Regulations.
    """

    @staticmethod
    def validate_token(auth_header):
        if not auth_header or not auth_header.startswith("Bearer "):
            return False, "Missing or malformed Authorization header"
        
        token = auth_header.split(" ")[1]
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"], options={"verify_aud": False})
            return True, payload
        except jwt.ExpiredSignatureError:
            return False, "Token has expired"
        except jwt.InvalidTokenError:
            return False, "Invalid JWT Signature"

    @staticmethod
    def generate_bank_token(client_id="FNB-CORE-APP"):
        payload = {
            "iss": "FNB-Identity-Provider",
            "sub": client_id,
            "aud": "SIMO-RTGS-Gateway",
            "iat": datetime.datetime.now(datetime.timezone.utc),
            "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)
        }
        return jwt.encode(payload, SECRET_KEY, algorithm="HS256")

    @staticmethod
    def mask_iban(iban_str):
        if not iban_str or len(iban_str) < 10:
            return "********"
        return iban_str[:12] + "*" * (len(iban_str) - 16) + iban_str[-4:]

    @staticmethod
    def sanitize_payload(payload_dict):
        sanitized = payload_dict.copy()
        for k, v in sanitized.items():
            if "iban" in k.lower() or "acct" in k.lower() or "card" in k.lower():
                if isinstance(v, str):
                    sanitized[k] = BankingSecurityGovernance.mask_iban(v)
        return sanitized

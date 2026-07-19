import sys
import os
sys.path.insert(0, os.path.abspath("."))

import pytest
import json
from src.api.gateway import app
from src.adapters.iso20022_adapter import ISO20022Adapter
from src.security.governance import BankingSecurityGovernance

@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client

def test_health_check(client):
    res = client.get("/v1/integration/health")
    assert res.status_code == 200
    assert res.json["service_domain"] == "Payment Execution & Settlement (BIAN)"

def test_oauth2_token_issuance(client):
    payload = {
        "client_id": "FNB-CORE-APP",
        "client_secret": "fnb-secret-key-2026"
    }
    res = client.post("/v1/integration/auth/token", json=payload)
    assert res.status_code == 200
    assert "access_token" in res.json
    assert res.json["token_type"] == "Bearer"

def test_unauthorized_transfer_request(client):
    res = client.post("/v1/integration/iso20022/credit-transfer", json={})
    assert res.status_code == 401

def test_iban_masking_governance():
    raw_iban = "MZ590001000100234567891"
    masked = BankingSecurityGovernance.mask_iban(raw_iban)
    assert "MZ5900010001" in masked
    assert "7891" in masked
    assert "*" in masked
    assert raw_iban != masked

def test_iso20022_pacs008_xml_adapter():
    sample_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <Document xmlns="urn:iso:std:iso:20022:tech:xsd:pacs.008.001.08">
      <FIToFICstmrCdtTrf>
        <GrpHdr>
          <MsgId>FNB-TRANSFER-881</MsgId>
        </GrpHdr>
        <CdtTrfTxInf>
          <IntrBkSttlmAmt Ccy="MZN">500000.00</IntrBkSttlmAmt>
          <DbtrAcct>
            <Id><Othr><Id>MZ590001000100999999999</Id></Othr></Id>
          </DbtrAcct>
          <CdtrAcct>
            <Id><Othr><Id>MZ590003000200888888888</Id></Othr></Id>
          </CdtrAcct>
        </CdtTrfTxInf>
      </FIToFICstmrCdtTrf>
    </Document>"""

    parsed = ISO20022Adapter.parse_pacs008_xml(sample_xml)
    assert parsed["status"] == "VALID"
    assert parsed["amount"] == 500000.00
    assert parsed["currency"] == "MZN"
    assert parsed["msg_id"] == "FNB-TRANSFER-881"

def test_end_to_end_xml_credit_transfer(client):
    token_res = client.post("/v1/integration/auth/token", json={
        "client_id": "FNB-CORE-APP",
        "client_secret": "fnb-secret-key-2026"
    })
    token = token_res.json["access_token"]

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/xml"
    }

    sample_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <Document xmlns="urn:iso:std:iso:20022:tech:xsd:pacs.008.001.08">
      <FIToFICstmrCdtTrf>
        <GrpHdr>
          <MsgId>FNB-TRANSFER-881</MsgId>
        </GrpHdr>
        <CdtTrfTxInf>
          <IntrBkSttlmAmt Ccy="MZN">500000.00</IntrBkSttlmAmt>
          <DbtrAcct>
            <Id><Othr><Id>MZ590001000100999999999</Id></Othr></Id>
          </DbtrAcct>
          <CdtrAcct>
            <Id><Othr><Id>MZ590003000200888888888</Id></Othr></Id>
          </CdtrAcct>
        </CdtTrfTxInf>
      </FIToFICstmrCdtTrf>
    </Document>"""

    res = client.post("/v1/integration/iso20022/credit-transfer", data=sample_xml, headers=headers)
    assert res.status_code == 200
    assert res.json["gateway_status"] == "PROCESSED_SUCCESSFULLY"
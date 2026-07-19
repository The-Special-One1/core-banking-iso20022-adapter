import xmltodict
from dict2xml import dict2xml
import datetime

class ISO20022Adapter:
    """
    Enterprise Integration Adapter converting ISO 20022 XML Interbank Messages
    (pacs.008 Credit Transfer / pain.001 Customer Payment) into Core Banking JSON APIs.
    Aligned with BIAN Service Domain: Payment Execution & Settlement.
    """

    @staticmethod
    def parse_pacs008_xml(xml_string):
        """
        Parses pacs.008.001.08 XML interbank payment into structured JSON.
        """
        try:
            data = xmltodict.parse(xml_string)
            doc = data.get("Document", {})
            pacs = doc.get("FIToFICstmrCdtTrf", {})
            grpHdr = pacs.get("GrpHdr", {})
            cdtTrfTxInf = pacs.get("CdtTrfTxInf", {})

            if isinstance(cdtTrfTxInf, list):
                cdtTrfTxInf = cdtTrfTxInf[0]

            msg_id = grpHdr.get("MsgId")
            sttlm_amt = cdtTrfTxInf.get("IntrBkSttlmAmt", {})
            amount = float(sttlm_amt.get("#text", 0.0))
            currency = sttlm_amt.get("@Ccy", "MZN")

            debtor = cdtTrfTxInf.get("DbtrAcct", {}).get("Id", {}).get("Othr", {}).get("Id", "UNKNOWN_DEBTOR")
            creditor = cdtTrfTxInf.get("CdtrAcct", {}).get("Id", {}).get("Othr", {}).get("Id", "UNKNOWN_CREDITOR")

            return {
                "status": "VALID",
                "msg_id": msg_id,
                "iso_type": "pacs.008.001.08",
                "debtor_iban": debtor,
                "creditor_iban": creditor,
                "amount": amount,
                "currency": currency,
                "timestamp": datetime.datetime.now().isoformat()
            }
        except Exception as e:
            return {
                "status": "INVALID_SCHEMA",
                "error": str(e)
            }

    @staticmethod
    def json_to_pacs002_xml(msg_id, status_code="ACCP"):
        """
        Generates pacs.002.001.10 Payment Status Report XML response.
        ACCP = Accepted Customer Payment / FI Settled
        """
        pacs002_dict = {
            "Document": {
                "@xmlns": "urn:iso:std:iso:20022:tech:xsd:pacs.002.001.10",
                "FIToFIPmtStsRpt": {
                    "GrpHdr": {
                        "MsgId": f"ACK-{msg_id}",
                        "CreDtTm": datetime.datetime.now().isoformat()
                    },
                    "TxInfAndSts": {
                        "OrgnlMsgId": msg_id,
                        "TxSts": status_code,
                        "ClrSysRef": "SIMO-MZ-RTGS"
                    }
                }
            }
        }
        return dict2xml(pacs002_dict)

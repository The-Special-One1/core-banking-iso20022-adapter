from flask import Flask, request, jsonify, Response
from flask_cors import CORS
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from src.adapters.iso20022_adapter import ISO20022Adapter
from src.security.governance import BankingSecurityGovernance

app = Flask(__name__)
CORS(app)

# 1. Rota de Autenticação Interbancária OAuth2 / JWT
@app.route("/v1/integration/auth/token", methods=["POST"])
def get_auth_token():
    data = request.get_json() or {}
    client_id = data.get("client_id", "FNB-CORE-APP")
    client_secret = data.get("client_secret", "")

    if client_id and client_secret == "fnb-secret-key-2026":
        token = BankingSecurityGovernance.generate_bank_token(client_id)
        return jsonify({
            "status": "APPROVED",
            "token_type": "Bearer",
            "expires_in": 3600,
            "access_token": token
        }), 200
    
    return jsonify({"status": "DENIED", "message": "Invalid Client Credentials"}), 401

# 2. Rota de Health Check BIAN
@app.route("/v1/integration/health", methods=["GET"])
def health_check():
    return jsonify({
        "service_domain": "Payment Execution & Settlement (BIAN)",
        "gateway_status": "OPERATIONAL",
        "supported_standards": ["ISO 20022 (pacs.008, pacs.002)", "OpenAPI 3.0.3"],
        "governance_layer": "Active (PCI-DSS / PII Masking & JWT Enforcement)"
    }), 200

# 3. Gateway de Processamento ISO 20022 pacs.008
@app.route("/v1/integration/iso20022/credit-transfer", methods=["POST"])
def process_credit_transfer():
    auth_header = request.headers.get("Authorization")
    is_valid, payload_or_err = BankingSecurityGovernance.validate_token(auth_header)
    if not is_valid:
        return jsonify({"error": "Unauthorized", "details": payload_or_err}), 401

    content_type = request.headers.get("Content-Type", "")
    
    if "xml" in content_type:
        raw_xml = request.data.decode("utf-8")
        parsed_data = ISO20022Adapter.parse_pacs008_xml(raw_xml)
        
        if parsed_data.get("status") == "INVALID_SCHEMA":
            return jsonify(parsed_data), 400

        sanitized_log = BankingSecurityGovernance.sanitize_payload(parsed_data)
        print(f"[AUDIT LOG] ISO 20022 Transaction Processed: {sanitized_log}")

        if "xml" in request.headers.get("Accept", ""):
            xml_ack = ISO20022Adapter.json_to_pacs002_xml(parsed_data.get("msg_id", "UNKNOWN"))
            return Response(xml_ack, mimetype="application/xml"), 200

        return jsonify({
            "gateway_status": "PROCESSED_SUCCESSFULLY",
            "iso_mapping": "pacs.008 -> Core Banking Ledger",
            "transaction_details": sanitized_log
        }), 200

    json_data = request.get_json() or {}
    sanitized_log = BankingSecurityGovernance.sanitize_payload(json_data)
    print(f"[AUDIT LOG] JSON REST Transaction Processed: {sanitized_log}")

    return jsonify({
        "gateway_status": "PROCESSED_SUCCESSFULLY",
        "iso_ref": "pacs.008.001.08",
        "transaction_id": f"TXN-FNB-{json_data.get("msg_id", "9901")}",
        "processed_details": sanitized_log
    }), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)

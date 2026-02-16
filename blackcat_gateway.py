import os
import logging
import requests
from typing import Optional, Dict, Any

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BlackCatGateway:

    def __init__(self):
        raw_key = os.environ.get("PICATIC_API_KEY", "")
        self.api_key = raw_key.strip()

        if not self.api_key:
            raise ValueError("PICATIC_API_KEY deve estar configurada")

        self.base_url = "https://api.blackcatpagamentos.online/api"
        logger.info("Black Cat Gateway v2 inicializado")

    def _get_headers(self) -> Dict[str, str]:
        return {
            "Content-Type": "application/json",
            "X-API-Key": self.api_key,
        }

    def create_pix(
        self,
        customer_name: str,
        customer_email: str,
        customer_cpf: str,
        customer_phone: str,
        amount: float = 147.94,
        description: str = "Curso IA do Futuro",
        postback_url: Optional[str] = None,
        external_ref: Optional[str] = None,
    ) -> Dict[str, Any]:
        try:
            clean_cpf = "".join(filter(str.isdigit, customer_cpf or ""))
            clean_phone = "".join(filter(str.isdigit, customer_phone or ""))

            logger.info(f"Criando PIX Black Cat v2 - Cliente: {customer_name}")
            logger.info(f"Valor: R$ {amount:.2f}")

            amount_cents = round(amount * 100)

            payload: Dict[str, Any] = {
                "amount": amount_cents,
                "currency": "BRL",
                "paymentMethod": "pix",
                "items": [
                    {
                        "title": description,
                        "unitPrice": amount_cents,
                        "quantity": 1,
                        "tangible": False,
                    }
                ],
                "customer": {
                    "name": customer_name,
                    "email": customer_email,
                    "phone": clean_phone,
                    "document": {
                        "number": clean_cpf,
                        "type": "cpf",
                    },
                },
                "pix": {
                    "expiresInDays": 1,
                    "returnBase64": True,
                },
            }

            if postback_url:
                payload["postbackUrl"] = postback_url
            if external_ref:
                payload["externalRef"] = external_ref

            url = f"{self.base_url}/sales/create-sale"
            response = requests.post(url, json=payload, headers=self._get_headers(), timeout=30)
            logger.info(f"Black Cat Response: HTTP {response.status_code}")

            if response.status_code in (200, 201):
                data = response.json()
                
                if data.get("success"):
                    core = data.get("data", {})
                    
                    tx_id = core.get("transactionId")
                    status = core.get("status", "PENDING")
                    
                    payment_data = core.get("paymentData", {})
                    pix_code = payment_data.get("copyPaste") or payment_data.get("qrCode")
                    qr_code_base64 = payment_data.get("qrCodeBase64")
                    expires_at = payment_data.get("expiresAt")

                    logger.info(f"PIX Black Cat v2 criado - ID: {tx_id}")

                    return {
                        "success": True,
                        "transaction_id": tx_id,
                        "pix_code": pix_code,
                        "qr_code_base64": qr_code_base64,
                        "amount": amount,
                        "status": status,
                        "expires_at": expires_at,
                        "invoice_url": core.get("invoiceUrl"),
                        "raw_response": data,
                    }
                else:
                    return {
                        "success": False,
                        "error": data.get("message", "Erro desconhecido"),
                    }

            return {
                "success": False,
                "error": f"Erro HTTP {response.status_code}: {response.text}",
                "status_code": response.status_code,
            }

        except requests.exceptions.RequestException as e:
            logger.error(f"Erro de requisição: {str(e)}")
            return {"success": False, "error": f"Erro de requisição: {str(e)}"}
        except Exception as e:
            logger.error(f"Erro inesperado: {str(e)}")
            return {"success": False, "error": f"Erro inesperado: {str(e)}"}

    def check_status(self, transaction_id: str) -> Dict[str, Any]:
        try:
            logger.info(f"Verificando status Black Cat v2: {transaction_id}")

            url = f"{self.base_url}/sales/{transaction_id}/status"
            response = requests.get(url, headers=self._get_headers(), timeout=30)
            
            logger.info(f"Status Response HTTP {response.status_code}: {response.text[:500]}")

            if response.status_code == 200:
                data = response.json()
                
                if data.get("success"):
                    core = data.get("data", {})
                    
                    status = core.get("status", "PENDING")
                    amount = core.get("amount")
                    paid_at = core.get("paidAt")

                    return {
                        "success": True,
                        "transaction_id": transaction_id,
                        "status": status,
                        "amount": amount,
                        "paid_at": paid_at,
                        "raw_response": data,
                    }
                else:
                    return {
                        "success": False,
                        "error": data.get("message", "Erro desconhecido"),
                    }

            return {
                "success": False,
                "error": f"Erro HTTP {response.status_code}: {response.text}",
                "status_code": response.status_code,
            }

        except requests.exceptions.RequestException as e:
            logger.error(f"Erro de requisição: {str(e)}")
            return {"success": False, "error": f"Erro de requisição: {str(e)}"}
        except Exception as e:
            logger.error(f"Erro inesperado: {str(e)}")
            return {"success": False, "error": f"Erro inesperado: {str(e)}"}


_gateway: Optional[BlackCatGateway] = None


def get_gateway() -> BlackCatGateway:
    global _gateway
    if _gateway is None:
        _gateway = BlackCatGateway()
    return _gateway


def create_blackcat_pix(
    customer_name: str,
    customer_email: str,
    customer_cpf: str,
    customer_phone: str,
    amount: float = 147.94,
    description: str = "Curso IA do Futuro",
    postback_url: Optional[str] = None,
    external_ref: Optional[str] = None,
) -> Dict[str, Any]:
    gateway = get_gateway()
    return gateway.create_pix(
        customer_name=customer_name,
        customer_email=customer_email,
        customer_cpf=customer_cpf,
        customer_phone=customer_phone,
        amount=amount,
        description=description,
        postback_url=postback_url,
        external_ref=external_ref,
    )


def check_blackcat_status(transaction_id: str) -> Dict[str, Any]:
    gateway = get_gateway()
    return gateway.check_status(transaction_id)

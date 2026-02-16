import os
import time
import base64
import logging
import requests
from typing import Optional, Dict, Any

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class VulpexGateway:

    def __init__(self):
        self.base_url = os.getenv("VULPEX_BASE_URL", "https://api.vulpex.com.br").rstrip("/")
        self.api_key = os.environ.get("VULPEX_API_KEY")
        self.api_secret = os.environ.get("VULPEX_API_SECRET")

        if not self.api_key or not self.api_secret:
            raise ValueError("VULPEX_API_KEY e VULPEX_API_SECRET devem estar configuradas")

        self._token = None
        self._token_expiry_epoch = 0

        logger.info("Vulpex Gateway inicializado")

    def _basic_auth_header(self) -> str:
        credentials = base64.b64encode(f"{self.api_key}:{self.api_secret}".encode()).decode()
        return f"Basic {credentials}"

    def get_token(self) -> str:
        now = int(time.time())
        if self._token and now < self._token_expiry_epoch:
            return self._token

        try:
            logger.info("Obtendo token Vulpex...")
            r = requests.post(
                f"{self.base_url}/api/auth",
                headers={"Authorization": self._basic_auth_header()},
                timeout=30,
            )
            r.raise_for_status()
            data = r.json()

            if not data.get("success") and "token" not in data:
                raise RuntimeError(f"Falha ao autenticar: {data}")

            token = data.get("token")
            expires_in_ms = int(data.get("expiresIn", 1800000))
            
            self._token = token
            self._token_expiry_epoch = now + max(60, (expires_in_ms // 1000) - 60)

            logger.info("Token Vulpex obtido com sucesso")
            return token

        except Exception as e:
            logger.error(f"Erro ao obter token Vulpex: {str(e)}")
            raise

    def _bearer_headers(self, extra: Optional[Dict] = None) -> Dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.get_token()}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if extra:
            headers.update(extra)
        return headers

    def create_pix(
        self,
        customer_name: str,
        customer_email: str,
        customer_cpf: str,
        customer_phone: str,
        amount: float = 147.94,
        description: str = "Curso IA do Futuro",
        postback_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        try:
            clean_cpf = "".join(filter(str.isdigit, customer_cpf or ""))
            clean_phone = "".join(filter(str.isdigit, customer_phone or ""))
            
            if clean_cpf and len(clean_cpf) < 11:
                clean_cpf = clean_cpf.zfill(11)
            
            if clean_phone and len(clean_phone) > 11 and clean_phone.startswith('55'):
                clean_phone = clean_phone[2:]

            logger.info(f"Criando PIX Vulpex - Cliente: {customer_name}")
            logger.info(f"CPF: {clean_cpf}, Telefone: {clean_phone}")
            logger.info(f"Valor: R$ {amount:.2f}")

            amount_cents = int(round(amount * 100))

            payload: Dict[str, Any] = {
                "amountInCents": amount_cents,
                "description": description[:140] if description else "Pagamento",
                "customer": {
                    "name": customer_name.strip() if customer_name else "Cliente",
                    "email": customer_email.strip() if customer_email else "cliente@email.com",
                    "documentType": "cpf",
                    "document": clean_cpf,
                },
            }
            
            if clean_phone:
                payload["customer"]["phone"] = clean_phone

            if postback_url:
                payload["postbackUrl"] = postback_url

            logger.info(f"Payload Vulpex: {payload}")

            url = f"{self.base_url}/api/v1/pix/in/qrcode"
            response = requests.post(url, json=payload, headers=self._bearer_headers(), timeout=30)
            logger.info(f"Vulpex Response: HTTP {response.status_code}")

            if response.status_code in (200, 201):
                data = response.json()
                
                if data.get("success"):
                    core = data.get("data", {})
                    
                    tx_id = core.get("id")
                    status = core.get("status", "pending")
                    
                    pix_data = core.get("pix", {})
                    pix_code = pix_data.get("emv", "")
                    qr_code_base64 = pix_data.get("qrCode", "")

                    logger.info(f"PIX Vulpex criado - ID: {tx_id}")

                    return {
                        "success": True,
                        "transaction_id": tx_id,
                        "pix_code": pix_code,
                        "qr_code_base64": qr_code_base64,
                        "amount": amount,
                        "status": status,
                        "raw_response": data,
                    }
                else:
                    error_msg = data.get("message", "Erro desconhecido")
                    logger.error(f"Erro Vulpex: {error_msg}")
                    return {
                        "success": False,
                        "error": error_msg,
                    }

            logger.error(f"Erro HTTP {response.status_code}: {response.text}")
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
            logger.info(f"Verificando status Vulpex: {transaction_id}")

            url = f"{self.base_url}/api/v1/transactions/{transaction_id}"
            response = requests.get(url, headers=self._bearer_headers(), timeout=30)
            
            logger.info(f"Status Response HTTP {response.status_code}")

            if response.status_code == 200:
                data = response.json()
                
                if data.get("success"):
                    core = data.get("data", {})
                    
                    status = core.get("status", "pending")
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


_gateway: Optional[VulpexGateway] = None


def get_gateway() -> VulpexGateway:
    global _gateway
    if _gateway is None:
        _gateway = VulpexGateway()
    return _gateway


def create_vulpex_pix(
    customer_name: str,
    customer_email: str,
    customer_cpf: str,
    customer_phone: str,
    amount: float = 147.94,
    description: str = "Curso IA do Futuro",
    postback_url: Optional[str] = None,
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
    )


def check_vulpex_status(transaction_id: str) -> Dict[str, Any]:
    gateway = get_gateway()
    return gateway.check_status(transaction_id)

# backend/blockchain_client.py

from web3 import Web3
import json
import os
from pathlib import Path
from dotenv import load_dotenv
from typing import Optional   # <-- add this

# Load environment variables from backend/.env
load_dotenv()

# --- CONFIG from environment variables ---
RPC_URL = os.getenv("RPC_URL", "").strip()
PRIVATE_KEY = os.getenv("PRIVATE_KEY", "").strip()
ACCOUNT_ADDRESS_RAW = os.getenv("ACCOUNT_ADDRESS", "").strip()
CONTRACT_ADDRESS_RAW = os.getenv("CONTRACT_ADDRESS", "").strip()
ABI_PATH = os.getenv("ABI_PATH", "ChainGuardAlerts_abi.json")
CHAIN_ID = int(os.getenv("CHAIN_ID", "11155111"))  # Sepolia default

w3 = None
contract = None
ACCOUNT_ADDRESS = None
CONTRACT_ADDRESS = None


def _to_checksum(addr: str) -> str:
    """
    Safely convert any 0x... address (even all-lowercase) to checksum.
    Raises if the string is not a valid hex address.
    """
    addr = addr.strip()
    if not addr.startswith("0x"):
        raise ValueError("Invalid address (must start with 0x): {}".format(addr))
    return Web3.to_checksum_address(addr.lower())


# ---- Initialize Web3 and contract ----
try:
    if not RPC_URL:
        raise ValueError("RPC_URL not set in .env")
    if not PRIVATE_KEY:
        raise ValueError("PRIVATE_KEY not set in .env")
    if not ACCOUNT_ADDRESS_RAW:
        raise ValueError("ACCOUNT_ADDRESS not set in .env")
    if not CONTRACT_ADDRESS_RAW or CONTRACT_ADDRESS_RAW == "0xContractAddress":
        raise ValueError(
            "CONTRACT_ADDRESS not set correctly in .env; "
            "use your real deployed contract address (0x...)"
        )

    w3 = Web3(Web3.HTTPProvider(RPC_URL))

    if not w3.is_connected():
        raise RuntimeError("Cannot connect to RPC_URL: {}".format(RPC_URL))

    ACCOUNT_ADDRESS = _to_checksum(ACCOUNT_ADDRESS_RAW)
    CONTRACT_ADDRESS = _to_checksum(CONTRACT_ADDRESS_RAW)

    abi_path = Path(__file__).parent / ABI_PATH
    if not abi_path.exists():
        raise FileNotFoundError("ABI file not found at {}".format(abi_path))

    with open(abi_path, "r", encoding="utf-8") as f:
        CONTRACT_ABI = json.load(f)

    contract = w3.eth.contract(address=CONTRACT_ADDRESS, abi=CONTRACT_ABI)

    print("[INFO] Blockchain client initialized.")
    print("[INFO] Using contract {} on chain {}".format(CONTRACT_ADDRESS, CHAIN_ID))

except Exception as e:
    print("Warning: Failed to initialize blockchain client: {}".format(e))
    print("Blockchain alerts will be disabled.")
    w3 = None
    contract = None


def send_alert(wallet: str, risk_score: float) -> Optional[str]:
    """
    Call reportAlert(wallet, riskScore) on the ChainGuardAlerts contract.
    risk_score is expected on 0–100 scale.
    Returns transaction hash (hex string), or None if blockchain is disabled.
    """
    if w3 is None or contract is None:
        # Graceful no-op; caller can check for None
        return None

    if not PRIVATE_KEY or not ACCOUNT_ADDRESS:
        raise RuntimeError("PRIVATE_KEY or ACCOUNT_ADDRESS not configured.")

    wallet_checksum = _to_checksum(wallet)
    risk_uint8 = int(min(max(float(risk_score), 0.0), 100.0))

    nonce = w3.eth.get_transaction_count(ACCOUNT_ADDRESS)

    tx = contract.functions.reportAlert(
        wallet_checksum,
        risk_uint8,
    ).build_transaction(
        {
            "from": ACCOUNT_ADDRESS,
            "nonce": nonce,
            "chainId": CHAIN_ID,
            "gas": 200000,
            "gasPrice": w3.eth.gas_price,
        }
    )

    signed = w3.eth.account.sign_transaction(tx, private_key=PRIVATE_KEY)
    tx_hash = w3.eth.send_raw_transaction(signed.rawTransaction)
    return tx_hash.hex()

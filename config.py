import os
import secrets

# FLAW 3 (A02:2021 - Cryptographic Failures / CWE-321: Use of Hard-coded Cryptographic key)
# The cryptographic signing key used by Flask to sign session cookies is hardcoded
# directly in the public source code. Anyone who reads the repository can forge
# valid session cookies for any user without knowing their password.
SECRET_KEY = "18fd24bf6a2ad4dac04a33963db1c42f"

# FIX 3: Comment out the hardcoded key above and uncomment the line below.
# SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

"""Subscription gating: HMAC-signed tier keys, 403 on bad/expired, rotation.

Same shape as AgentPulse/ModelPulse subs (team convention):
key = tp_<tier>_<b64(user|tier|expiry)>_<hmac16>
verify -> {"ok", "reason" in {ok, 403 invalid_signature, 403 expired, 403 malformed}}
"""
import base64
import hashlib
import hmac
import time


class Sub:
    def __init__(self, secret, now=None):
        self.secret = str(secret).encode("utf-8")
        self.now = now if now is not None else time.time()

    # -- minting -----------------------------------------------------------
    def mint(self, user, tier, days=30):
        exp = int(self.now + days * 86400)
        body = f"{user}|{tier}|{exp}"
        sig = hmac.new(self.secret, body.encode("utf-8"), hashlib.sha256).hexdigest()[:16]
        b64 = base64.urlsafe_b64encode(body.encode("utf-8")).decode("ascii").rstrip("=")
        return f"tp_{tier.lower()}_{b64}_{sig}"

    # -- verification --------------------------------------------------------
    def verify(self, key):
        fail = {"ok": False, "user": None, "tier": None}
        try:
            parts = key.split("_")
            if len(parts) != 4 or parts[0] != "tp":
                return {**fail, "reason": "403 malformed"}
            tier = parts[1].upper()
            body = base64.urlsafe_b64decode(parts[2] + "=" * (-len(parts[2]) % 4)).decode("utf-8")
            user, t_exp, exp = body.split("|")
            expect = hmac.new(self.secret, body.encode("utf-8"), hashlib.sha256).hexdigest()[:16]
            if not hmac.compare_digest(expect, parts[3]):
                return {"ok": False, "reason": "403 invalid_signature", "user": user, "tier": t_exp}
            if int(exp) < self.now:
                return {"ok": False, "reason": "403 expired", "user": user, "tier": t_exp}
            return {"ok": True, "reason": "ok", "user": user, "tier": t_exp, "expires": int(exp)}
        except Exception:
            return {**fail, "reason": "403 malformed"}

    # -- rotation ------------------------------------------------------------
    def rotate(self, new_secret):
        return Sub(new_secret, self.now)

import re
import time
from typing import Any, Dict, List, Optional

# BlinkUp Manager (read-only/planning + safe UX helpers)
# IMPORTANT:
# - Does NOT generate enrollment tokens.
# - Does NOT bypass Smarter/Electric Imp authentication.
# - Does NOT reset devices.
# - Does NOT store Wi-Fi passwords in logs/events.
# - Optical transmission is only allowed as an explicit user-confirmed action and
#   only when the user supplies their own external/vendor-provided BlinkUp payload.

SUPPORTED_WIFI_BANDS = ["2.4GHz (required for Electric Imp BlinkUp)"]
UNSUPPORTED_WIFI_BANDS = ["5GHz only (not compatible for BlinkUp provisioning)"]

LED_PATTERNS = [
    {"pattern": "Slow green blink", "meaning": "Device attempting Wi-Fi connection / joining", "action": "Wait; confirm 2.4GHz Wi-Fi and password."},
    {"pattern": "Solid/steady green (varies by device)", "meaning": "Connected/online (device-specific)", "action": "Run discovery scan to confirm IP/MAC."},
    {"pattern": "Slow red/orange blink", "meaning": "Not connected to Wi-Fi / setup mode or error (device-specific)", "action": "Check Wi-Fi, move closer to router, retry BlinkUp via official method."},
    {"pattern": "Rapid red/orange blink", "meaning": "BlinkUp/config error or connection failure (device-specific)", "action": "Power-cycle only if user chooses manually; do not factory reset. Retry with official BlinkUp app."},
    {"pattern": "Alternating colors during BlinkUp", "meaning": "Optical data being received", "action": "Keep screen steady at sensor distance until pattern completes."},
    {"pattern": "No LED", "meaning": "No power / LED obscured / different state", "action": "Check power safely. Do not disassemble or reset."},
]

COMPATIBILITY_NOTES = [
    "Electric Imp BlinkUp uses an optical sensor on the device and a screen flash pattern from a phone/app.",
    "Official BlinkUp SDK/apps are the supported way to generate valid enrollment/config payloads.",
    "Smarter production devices are enrolled to Smarter's Electric Imp product/account; Wi-Fi provisioning alone does NOT grant local control or cloud ownership.",
    "Browser-based BlinkUp: technically possible only with a correct BlinkUp payload/encoder; this app does NOT generate valid enrollment tokens.",
    "Android/iOS: official Electric Imp/Smarter/vendor apps are most compatible. Browser support varies by screen brightness, refresh rate, and sensor.",
    "ESP32/external optical tools: possible in principle for BlinkUp signal generation, but valid enrollment token/payload still required for production devices.",
]


def redact_ssid(ssid: str) -> str:
    ssid = (ssid or "").strip()
    if not ssid:
        return ""
    if len(ssid) <= 2:
        return "*" * len(ssid)
    return ssid[:1] + "*" * (len(ssid) - 2) + ssid[-1:]


def validate_wifi_config(payload: Dict[str, Any]) -> Dict[str, Any]:
    ssid = (payload.get("ssid") or "").strip()
    password = payload.get("password") or ""
    security = (payload.get("security") or "wpa2").strip().lower()
    band = (payload.get("band") or "2.4ghz").strip().lower()
    region = (payload.get("region") or "").strip().upper()

    errors: List[str] = []
    warnings: List[str] = []

    if not ssid:
        errors.append("SSID is required.")
    if len(ssid.encode("utf-8")) > 32:
        errors.append("SSID is too long (max 32 bytes).")
    if "\n" in ssid or "\r" in ssid:
        errors.append("SSID contains invalid newline characters.")

    if security not in {"wpa2", "wpa", "wep", "open"}:
        warnings.append("Unknown security type selected; WPA2/WPA is recommended for compatibility checks.")
    if security == "open":
        warnings.append("Open Wi-Fi is not recommended. Credentials are still handled as sensitive.")
    if security == "wep":
        warnings.append("WEP is legacy and may be unreliable.")

    if "5" in band and "2.4" not in band:
        errors.append("5GHz-only Wi-Fi is not compatible with Electric Imp BlinkUp provisioning. Use 2.4GHz.")
    else:
        warnings.append("Ensure the selected network is 2.4GHz during BlinkUp (many imp devices do not support 5GHz).")

    if password and len(password.encode("utf-8")) < 8 and security in {"wpa2", "wpa"}:
        warnings.append("WPA/WPA2 passwords are usually 8+ characters; verify the password.")
    if len(password.encode("utf-8")) > 63:
        errors.append("Wi-Fi password is too long (max 63 bytes for WPA2 passphrase).")

    if not region:
        warnings.append("Region/country not specified. BlinkUp uses region-specific Wi-Fi settings; use the official app flow for production devices.")

    # Never return password
    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "normalized": {
            "ssid": ssid,
            "ssid_redacted": redact_ssid(ssid),
            "security": security,
            "band": "2.4ghz",
            "region": region or None,
            "password_length": len(password),
            "password_provided": bool(password),
        },
    }


def blinkup_info() -> Dict[str, Any]:
    return {
        "module": "Electric Imp BlinkUp Manager (safe planning/diagnostics mode)",
        "status": "limited",
        "can_generate_enrollment_tokens": False,
        "can_bypass_smarter_cloud_enrollment": False,
        "can_reset_devices": False,
        "supports_optical_transmission": False,
        "official_sdk": {
            "name": "Electric Imp BlinkUp SDK (iOS/Android)",
            "notes": "Official SDKs are provided by Electric Imp for embedding BlinkUp in apps. Production device enrollment tokens are controlled by the device manufacturer/product owner (Smarter).",
            "docs": [
                "https://developer.electricimp.com/manufacturing/sdkdocs",
                "https://developer.electricimp.com/manufacturing/blinkup",
                "https://developer.electricimp.com/manufacturing/factoryblinkupfixture",
            ],
        },
        "open_source_references": [
            {"name": "electricimp/BlinkUpSDK-iOS (samples/docs ecosystem)", "url": "https://github.com/electricimp/BlinkUpSDK-iOS", "note": "Official SDK sample/repo entry point (availability may vary)."},
            {"name": "electricimp/blinkup_tuner", "url": "https://github.com/electricimp/blinkup_tuner", "note": "Tuning/diagnostic utility related to BlinkUp optical performance."},
        ],
        "external_tools": [
            {"name": "Official Electric Imp / Smarter mobile app BlinkUp flow", "type": "mobile", "status": "recommended_for_production_smarter_devices"},
            {"name": "Electric Imp BlinkUp Fixture (factory)", "type": "hardware", "status": "manufacturer/factory use"},
            {"name": "ESP32-based optical transmitter (custom)", "type": "experimental", "status": "possible_only_with_valid_payload; not implemented here"},
        ],
        "wifi_requirements": {
            "band": "2.4GHz required for most/all Electric Imp BlinkUp devices",
            "security": "WPA/WPA2 common; depends on device/impOS support",
            "notes": [
                "Use a 2.4GHz SSID (or temporarily disable 5GHz steering).",
                "Keep phone screen brightness high and steady during optical BlinkUp.",
                "BlinkUp config includes Wi-Fi + enrollment info; enrollment token is product-specific.",
            ],
        },
        "compatibility_matrix": [
            {"platform": "Android (official app)", "blinkup": "best", "notes": "Official app/SDK path recommended."},
            {"platform": "iOS (official app)", "blinkup": "good", "notes": "Official app/SDK path recommended; screen timing can vary by model."},
            {"platform": "Browser (this app)", "blinkup": "planning_only", "notes": "No valid enrollment token generation. Can guide and log checks only."},
            {"platform": "ESP32 optical tool", "blinkup": "experimental", "notes": "Requires valid payload/token from authorized source; not generated here."},
        ],
        "led_diagnostics": LED_PATTERNS,
        "limitations": COMPATIBILITY_NOTES,
    }


def compatibility_check(payload: Dict[str, Any]) -> Dict[str, Any]:
    wifi = validate_wifi_config(payload)
    platform = (payload.get("platform") or "browser").strip().lower()
    device_model = (payload.get("device_model") or "").strip()
    has_official_app = bool(payload.get("has_official_app"))
    has_vendor_token = bool(payload.get("has_vendor_token"))  # user-supplied, not generated
    on_same_lan = bool(payload.get("on_same_lan", True))

    blockers: List[str] = []
    recs: List[str] = []
    if not wifi["ok"]:
        blockers.extend(wifi["errors"])

    if platform == "browser":
        recs.append("Browser cannot generate official Electric Imp enrollment tokens. Use this wizard for planning/discovery/logging only.")
    if not has_official_app:
        recs.append("For Smarter production devices, prefer the official Smarter/Electric Imp BlinkUp flow for actual enrollment.")
    if not has_vendor_token:
        recs.append("No vendor-provided enrollment payload/token supplied. Wi-Fi-only provisioning cannot be completed by this app.")
    if not on_same_lan:
        recs.append("After pairing, the Umbrel/HA host must be on the same LAN to auto-discover the device IP/MAC.")
    if device_model.upper() in {"SMKET01", "SMC01", "SFC01"}:
        recs.append("This is a Smarter Electric Imp production device. Cloud enrollment remains controlled by Smarter/Electric Imp.")

    # Provisioning independence answer (evidence-based)
    independence = {
        "wifi_provisioning_independent_of_smarter_cloud": "partially_possible_in_theory_but_not_practically_useful_here",
        "explanation": [
            "BlinkUp can transmit Wi-Fi configuration to an imp device, but production devices also require enrollment/plan association handled by the manufacturer's Electric Imp product.",
            "Without Smarter's production enrollment/token (or an authorized migration path), Wi-Fi-only provisioning does not restore Smarter cloud control and does not create a local control API.",
            "This project will not generate or guess enrollment tokens and will not bypass authentication.",
        ],
    }

    return {
        "ok": len(blockers) == 0,
        "wifi": wifi,
        "blockers": blockers,
        "recommendations": recs,
        "platform": platform,
        "device_model": device_model or None,
        "can_proceed_to_guided_pairing": len(blockers) == 0,
        "can_transmit_optical_in_this_app": False,
        "provisioning_independence": independence,
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }

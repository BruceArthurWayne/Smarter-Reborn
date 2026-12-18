# Cloud Bridge and Firebase research

The Cloud Bridge is a proposed integration. No standalone working bridge was found in the source trees. The available parts are:

- [Public service checks](../app/backend/services.py) and [cloud findings](../CLOUD-STATUS.md).
- [HA cloud and Firebase adapter](../ha/custom_components/smarter_reborn/cloud.py), [client research](../ha/docs/PYPI-SMARTER-CLIENT-0.2.4-ANALYSIS.md) and [dependency notes](../ha/docs/CLOUD-DEPENDENCY-REPORT.md).
- [Historical recovery prototype](recovery.py), [local evidence helpers](network_diagnostics.py) and [OpenBlinkUp diagnostics](../openblinkup/openblinkup/cloud_diag.py). These research modules are outside the production Docker context. Historical imports may need both `app/backend` and `research` on the Python path.

No vendor credentials, private records or third-party client sources are included. A supported bridge needs owner authorisation and a fresh device observation. The experimental optical code is separate from the dashboard and is not a supported provisioning method.

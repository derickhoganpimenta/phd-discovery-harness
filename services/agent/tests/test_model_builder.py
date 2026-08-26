"""Tests for operational model inference."""

from agent.inference.model_builder import infer_model
from agent.synthesis.openapi_builder import synthesize


def test_form_probe_hints_preserve_schema_types():
    observations = [
        {
            "action": {"type": "form_probe", "operation": "member.create"},
            "state": {
                "payload_template": {
                    "first_name": "Harness",
                    "last_name": "Probe1",
                    "email": "probe@example.com",
                    "phone": "555-0100",
                    "status": "active",
                }
            },
        }
    ]

    model = infer_model(observations, None)
    member_create = next(op for op in model["operations"] if op["name"] == "member.create")
    schema = member_create["requestBody"]["content"]["application/json"]["schema"]

    assert schema["properties"]["first_name"] == {"type": "string"}
    assert schema["example"]["email"] == "probe@example.com"

    openapi, manifest = synthesize("pilot", model)
    assert openapi["paths"]
    assert manifest["postman_collection"]["item"]

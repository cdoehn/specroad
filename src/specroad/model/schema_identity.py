"""Distribution schema identities and metadata; not user-defined registration."""

DIALECT = "https://json-schema.org/draft/2020-12/schema"
CATALOG_VERSION = "1.0.0"
CATEGORIES = ("artifact", "configuration", "mapping", "result", "exchange", "request")
ENVELOPE_ID = "json-envelope-v2"
RESULT_IDS = (ENVELOPE_ID, "help-v1", "version-info-v1", "command-description-v1",
              "capabilities-v1", "schema-catalog-v1", "schema-document-v1", "sarif-specroad-v1", "environment-v1",
              "document-work-v1", "import-plan-work-v1", "work-evaluation-v1", "project-init-v1", "project-inspect-v1", "artifact-show-v1", "artifact-trace-v1", "artifact-why-v1", "artifact-impact-v1",
              "artifact-query-v1", "artifact-diff-v1", "configuration-evaluation-v1", "roadmap-explain-v1", "exchange-export-v1", "bundle-create-v1", "proposal-return-export-v1", "bundle-verify-v1", "bundle-extract-v1", "document-read-v1", "model-validation-v1", "project-lock-v1")
RESULT_IDS += ('proposal-validation-v1', 'proposal-check-v1', 'proposal-review-start-v1', 'proposal-review-v1', 'proposal-apply-v1')
RESULT_IDS += ('merge-conflicts-command-v1', 'migration-command-v1', 'work-command-v1', 'ai-runtime-verify-v1', 'ai-runtime-extract-v1')
RESULT_IDS += ('merge-resolve-command-v1', 'merge-preparation-v1')
RESULT_IDS += ('merge-plan-command-v1', 'merge-publication-plan-v1', 'merge-apply-command-v1')
CHANGE_PLAN_VERSION = "1.2.0"
CHANGE_PLAN_FAMILY = "change-plan"
CHANGE_PLAN_ID = "urn:specroad:schema:" + CHANGE_PLAN_VERSION + ":" + CHANGE_PLAN_FAMILY
CHANGE_PLAN_SCOPE = "change_plan_fields_only"


def identity_metadata(schema_id):
    """Return (version, category, scope), or None for an unknown ID family.

    Knowing a family never registers a schema. Exact availability is exclusively
    determined by the trusted distribution provider index.
    """
    if schema_id == 'release-readiness-v2':
        return ('2.0.0', 'result', 'result_fields_only')
    if schema_id == 'artifact-impact-v1':
        return ('1.1.0', 'result', 'result_fields_only')
    if schema_id in RESULT_IDS:
        return ("2.1.0" if schema_id == ENVELOPE_ID else "1.0.0",
                "exchange" if schema_id == "sarif-specroad-v1" else "result",
                "sarif_projection_only" if schema_id == "sarif-specroad-v1" else "result_fields_only")
    parts = schema_id.split(":", 4)
    if len(parts) != 5 or parts[:3] != ["urn", "specroad", "schema"]:
        return None
    category_scopes = {"artifact-common": ("artifact", "common_fields_only"),
        "artifact-domain": ("artifact", "domain_fields_only"),
        "artifact-plan": ("artifact", "plan_projection_fields_only"),
        "artifact-record": ("artifact", "record_fields_only"),
        "project-configuration": ("configuration", "configuration_fields_only"),
        CHANGE_PLAN_FAMILY: ("exchange", CHANGE_PLAN_SCOPE),
        "request": ("request", "request_fields_only")}
    family = parts[4].split(":", 1)[0]
    if family not in category_scopes:
        return None
    return (parts[3], *category_scopes[family])

RESULT_IDS += ('analyzer-descriptor-v1', 'analyzer-inputs-v1', 'analyzer-request-v1', 'analyzer-report-v1', 'analyzer-package-v1', 'analyzer-directory-v1', 'analyzer-inspection-v1')

RESULT_IDS += ('config-show-v1',)

RESULT_IDS += ('native-authoring-command-v1', 'plan-authoring-command-v1',)

RESULT_IDS += ('plan-context-v1', 'plan-step-context-v1', 'plan-observation-command-v1',)

RESULT_IDS += ('code-ref-check-v1', 'acceptance-read-v1', 'format-check-v1', 'native-lint-v1',
    'verification-coverage-v1', 'release-readiness-v2', 'proposal-authoring-v1',
    'proposal-show-v1', 'raw-import-command-v1', 'raw-import-execution-v1')

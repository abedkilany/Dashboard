# W08 Comprehensive Test Execution Logs

Sanitized transcripts for exact revision `a105264fa7ecf78b91924e8a1b5f737e63eba58b`. Test IDs and terminal statuses are in `W08-COMPREHENSIVE-TEST-RECORDS.jsonl`. No customer data, production credentials, or secret values are included.

## `worker1-collection.log`

~~~~text
W08 Worker 1 discovery evidence
revision=a105264fa7ecf78b91924e8a1b5f737e63eba58b
command=/tmp/w08-worker1-venv/bin/python -m pytest --collect-only -q tests/connectors tests/discovery tests/test_metadata_migrations.py tests/test_api_contract.py
start_utc=2026-12-06T17:33:09Z
python=Python 3.12.14
pytest=8.3.5
result=280 pytest test IDs collected; 1 module collection ERROR in tests/test_api_contract.py; backend API discovered count UNKNOWN
--- captured stdout/stderr ---
tests/connectors/test_contract.py::test_contract_version_accepts_current_and_compatible_minor_versions
tests/connectors/test_contract.py::test_contract_version_rejects_unknown_or_malformed_versions[2.0]
tests/connectors/test_contract.py::test_contract_version_rejects_unknown_or_malformed_versions[0.9]
tests/connectors/test_contract.py::test_contract_version_rejects_unknown_or_malformed_versions[bad]
tests/connectors/test_contract.py::test_contract_version_rejects_unknown_or_malformed_versions[1.2.3]
tests/connectors/test_contract.py::test_contract_version_rejects_unknown_or_malformed_versions[1.-1]
tests/connectors/test_contract.py::test_source_identity_keeps_credentials_as_opaque_secret_reference
tests/connectors/test_contract.py::test_source_identity_accepts_omitted_and_explicit_true_read_only_values
tests/connectors/test_contract.py::test_limits_accept_ceiling_and_smaller_values
tests/connectors/test_contract.py::test_normalized_metadata_column_contract_preserves_identity_and_capability
tests/connectors/test_contract.py::test_limits_reject_values_outside_hard_boundaries[override0]
tests/connectors/test_contract.py::test_limits_reject_values_outside_hard_boundaries[override1]
tests/connectors/test_contract.py::test_limits_reject_values_outside_hard_boundaries[override2]
tests/connectors/test_contract.py::test_limits_reject_values_outside_hard_boundaries[override3]
tests/connectors/test_contract.py::test_limits_reject_values_outside_hard_boundaries[override4]
tests/connectors/test_contract.py::test_result_validation_enforces_page_rows_and_bytes
tests/connectors/test_contract.py::test_pool_configuration_is_bounded_and_nonzero
tests/connectors/test_contract.py::test_capability_requirements_fail_closed_for_missing_and_unknown_features
tests/connectors/test_contract.py::test_failure_mapping_is_stable_and_does_not_expose_diagnostics[authentication-CONNECTOR_AUTHENTICATION_FAILED-False]
tests/connectors/test_contract.py::test_failure_mapping_is_stable_and_does_not_expose_diagnostics[permission-CONNECTOR_PERMISSION_DENIED-False]
tests/connectors/test_contract.py::test_failure_mapping_is_stable_and_does_not_expose_diagnostics[source_unavailable-CONNECTOR_SOURCE_UNAVAILABLE-True]
tests/connectors/test_contract.py::test_failure_mapping_is_stable_and_does_not_expose_diagnostics[deadline-CONNECTOR_DEADLINE_EXCEEDED-True]
tests/connectors/test_contract.py::test_failure_mapping_is_stable_and_does_not_expose_diagnostics[schema_changed-CONNECTOR_SCHEMA_CHANGED-False]
tests/connectors/test_contract.py::test_cancellation_contract_preserves_cancellation_signal
tests/connectors/test_postgresql.py::test_catalog_discovery_enumerates_only_grants_and_qualifies_revision
tests/connectors/test_postgresql.py::test_catalog_discovery_denies_ungranted_scope_before_connection
tests/connectors/test_postgresql.py::test_row_allowlist_does_not_imply_metadata_discovery_grant
tests/connectors/test_postgresql.py::test_catalog_exact_object_lookup_narrows_a_schema_wide_grant
tests/connectors/test_postgresql.py::test_exact_granted_sequence_is_reported_as_unsupported_not_absent
tests/connectors/test_postgresql.py::test_catalog_discovery_continuation_is_strictly_bounded
tests/connectors/test_postgresql.py::test_read_context_and_forged_limits_fail_before_authorization_or_connect
tests/connectors/test_postgresql.py::test_postgres_metadata_read_is_read_only_parameterized_and_capped
tests/connectors/test_postgresql.py::test_structured_row_read_binds_filter_values_and_orders_by_unique_key
tests/connectors/test_postgresql.py::test_row_reads_reject_raw_sql_unlisted_objects_columns_and_filters[SELECT * FROM orders; DROP TABLE orders]
tests/connectors/test_postgresql.py::test_row_reads_reject_raw_sql_unlisted_objects_columns_and_filters[query1]
tests/connectors/test_postgresql.py::test_row_reads_reject_raw_sql_unlisted_objects_columns_and_filters[query2]
tests/connectors/test_postgresql.py::test_row_reads_reject_raw_sql_unlisted_objects_columns_and_filters[query3]
tests/connectors/test_postgresql.py::test_row_query_builder_rejects_unlisted_or_injected_operator
tests/connectors/test_postgresql.py::test_reserved_and_mixed_case_identifiers_are_quoted_after_allowlist
tests/connectors/test_postgresql.py::test_row_result_pagination_respects_page_and_total_row_caps
tests/connectors/test_postgresql.py::test_global_row_ceiling_detects_one_extra_row_without_silent_truncation
tests/connectors/test_postgresql.py::test_pagination_is_bounded_to_global_row_ceiling
tests/connectors/test_postgresql.py::test_invalid_or_disallowed_metadata_requests_fail_before_connection[select * from users-None-CONNECTOR_INVALID_REQUEST]
tests/connectors/test_postgresql.py::test_invalid_or_disallowed_metadata_requests_fail_before_connection[query1-None-CONNECTOR_INVALID_REQUEST]
tests/connectors/test_postgresql.py::test_invalid_or_disallowed_metadata_requests_fail_before_connection[query2--1-CONNECTOR_INVALID_REQUEST]
tests/connectors/test_postgresql.py::test_invalid_or_disallowed_metadata_requests_fail_before_connection[query3-10000-CONNECTOR_RESULT_LIMIT_EXCEEDED]
tests/connectors/test_postgresql.py::test_invalid_or_disallowed_metadata_requests_fail_before_connection[query4-None-CONNECTOR_UNSUPPORTED_CAPABILITY]
tests/connectors/test_postgresql.py::test_metadata_schema_discovery_requires_an_explicit_schema_grant
tests/connectors/test_postgresql.py::test_metadata_object_allowlist_permits_only_exact_discovery_objects
tests/connectors/test_postgresql.py::test_wrong_engine_is_unsupported_and_no_connection_is_opened
tests/connectors/test_postgresql.py::test_secret_references_are_resolved_per_source_without_cross_source_reuse
tests/connectors/test_postgresql.py::test_foreign_or_revoked_tenant_scope_is_denied_before_secret_resolution_and_connect
tests/connectors/test_postgresql.py::test_stale_source_revision_is_rechecked_atomically_before_connect
tests/connectors/test_postgresql.py::test_secret_resolution_failure_has_stable_error_without_secret_diagnostics
tests/connectors/test_postgresql.py::test_result_byte_limit_fails_closed_and_connection_is_closed
tests/connectors/test_postgresql.py::test_deadline_expires_while_resolving_secret_with_stable_code
tests/connectors/test_postgresql.py::test_driver_failures_are_stably_mapped_without_raw_diagnostics[42501-CONNECTOR_PERMISSION_DENIED]
tests/connectors/test_postgresql.py::test_driver_failures_are_stably_mapped_without_raw_diagnostics[42703-CONNECTOR_SCHEMA_CHANGED]
tests/connectors/test_postgresql.py::test_cancellation_cancels_driver_work_and_closes_connection
tests/connectors/test_postgresql.py::test_effective_connection_concurrency_obeys_pool_bound
tests/connectors/test_postgresql.py::test_capability_declaration_is_explicit_about_supported_operations
tests/connectors/test_source_lifecycle.py::test_create_is_tenant_owned_read_only_and_audited_without_secret_reference
tests/connectors/test_source_lifecycle.py::test_same_source_identifier_is_isolated_by_tenant_key
tests/connectors/test_source_lifecycle.py::test_duplicate_create_fails_only_within_same_tenant
tests/connectors/test_source_lifecycle.py::test_foreign_credential_reference_denies_before_create_side_effects
tests/connectors/test_source_lifecycle.py::test_revoked_or_unavailable_credential_authorization_fails_closed
tests/connectors/test_source_lifecycle.py::test_cross_tenant_source_lookup_and_delete_fail_without_mutation
tests/connectors/test_source_lifecycle.py::test_update_is_tenant_qualified_revision_aware_and_keeps_credential
tests/connectors/test_source_lifecycle.py::test_secret_rotation_authorizes_new_reference_before_atomic_mutation
tests/connectors/test_source_lifecycle.py::test_secret_rotation_updates_only_reference_and_audit_excludes_reference
tests/connectors/test_source_lifecycle.py::test_stale_revision_conflict_does_not_append_audit_event
tests/connectors/test_source_lifecycle.py::test_repository_failure_keeps_audit_and_configuration_unchanged
tests/connectors/test_source_lifecycle.py::test_repository_diagnostic_is_not_exposed_through_lifecycle_error_chain
tests/connectors/test_source_lifecycle.py::test_lookup_diagnostic_is_not_exposed_through_lifecycle_error_chain
tests/connectors/test_source_lifecycle.py::test_delete_is_tenant_qualified_and_audited_atomically
tests/connectors/test_source_lifecycle.py::test_secret_rotation_rejects_raw_secret_material[password=synthetic]
tests/connectors/test_source_lifecycle.py::test_secret_rotation_rejects_raw_secret_material[postgresql://user:pw@host/db]
tests/connectors/test_source_lifecycle.py::test_connector_identity_rejects_non_reference_credentials
tests/connectors/test_sqlserver.py::test_adapter_declares_only_implemented_read_and_discovery_capabilities
tests/connectors/test_sqlserver.py::test_query_values_are_bound_and_identifiers_are_allowlisted
tests/connectors/test_sqlserver.py::test_raw_sql_or_unapproved_identifiers_fail_before_session_open[SELECT * FROM sales.orders]
tests/connectors/test_sqlserver.py::test_raw_sql_or_unapproved_identifiers_fail_before_session_open[bad_query1]
tests/connectors/test_sqlserver.py::test_raw_sql_or_unapproved_identifiers_fail_before_session_open[bad_query2]
tests/connectors/test_sqlserver.py::test_raw_sql_or_unapproved_identifiers_fail_before_session_open[bad_query3]
tests/connectors/test_sqlserver.py::test_paging_is_stable_bounded_and_returns_explicit_continuation
tests/connectors/test_sqlserver.py::test_over_row_and_byte_ceiling_return_limit_error_without_partial_success
tests/connectors/test_sqlserver.py::test_invalid_page_tokens_and_wrong_engine_fail_closed
tests/connectors/test_sqlserver.py::test_driver_errors_map_to_sanitized_stable_codes
tests/connectors/test_sqlserver.py::test_timeout_and_caller_cancellation_cancel_and_close_session
tests/connectors/test_sqlserver.py::test_pool_configuration_is_bounded_and_passed_to_provider
tests/connectors/test_sqlserver.py::test_discovery_reads_metadata_only_for_allowlisted_objects
tests/connectors/test_sqlserver.py::test_schema_wide_column_discovery_requires_explicit_grant_and_limits_to_tabular_objects
tests/connectors/test_sqlserver.py::test_exact_object_metadata_grant_is_independent_of_row_read_allowlist
tests/connectors/test_sqlserver.py::test_catalog_discovery_enumerates_only_explicit_grants_with_revision_context
tests/connectors/test_sqlserver.py::test_catalog_discovery_rejects_ungranted_schema_before_opening_session
tests/connectors/test_sqlserver.py::test_row_allowlist_does_not_imply_metadata_discovery_grant
tests/connectors/test_sqlserver.py::test_catalog_exact_object_lookup_narrows_a_schema_wide_grant
tests/connectors/test_sqlserver.py::test_explicit_synonym_catalog_grant_is_reported_as_unsupported
tests/connectors/test_sqlserver_adversarial.py::test_permission_denial_is_sanitized_and_write_sql_is_never_sent
tests/connectors/test_sqlserver_adversarial.py::test_query_context_and_forged_resource_limits_fail_before_provider_access
tests/connectors/test_sqlserver_adversarial.py::test_filter_values_have_a_proposed_size_cap_and_reject_non_finite_numbers
tests/connectors/test_sqlserver_adversarial.py::test_source_lifecycle_blocks_cross_tenant_configuration_use
tests/connectors/test_sqlserver_adversarial.py::test_server_generated_filter_values_remain_parameters
tests/connectors/test_sqlserver_adversarial.py::test_bad_schema_or_table_and_unsupported_capability_fail_closed
tests/connectors/test_sqlserver_adversarial.py::test_one_over_row_and_byte_limits_are_denied_without_silent_partial_result
tests/connectors/test_sqlserver_adversarial.py::test_timeout_and_cancellation_cancel_and_close_sessions
tests/connectors/test_sqlserver_provider.py::test_provider_uses_tenant_revision_secret_authorization_and_validated_tls
tests/connectors/test_sqlserver_provider.py::test_same_source_id_in_another_tenant_fails_before_auth_resolution_or_connect
tests/connectors/test_sqlserver_provider.py::test_foreign_credential_is_denied_before_secret_resolution_or_connection
tests/connectors/test_sqlserver_provider.py::test_provider_rejects_non_read_only_effective_sql_permissions[roles0-permissions0]
tests/connectors/test_sqlserver_provider.py::test_provider_rejects_non_read_only_effective_sql_permissions[roles1-permissions1]
tests/connectors/test_sqlserver_provider.py::test_provider_rejects_non_read_only_effective_sql_permissions[roles2-permissions2]
tests/connectors/test_sqlserver_provider.py::test_provider_rejects_non_read_only_effective_sql_permissions[roles3-permissions3]
tests/connectors/test_sqlserver_provider.py::test_provider_rejects_non_read_only_effective_sql_permissions[roles4-permissions4]
tests/connectors/test_sqlserver_provider.py::test_provider_rejects_non_read_only_effective_sql_permissions[roles5-permissions5]
tests/connectors/test_sqlserver_provider.py::test_scoped_select_without_broad_db_datareader_role_is_accepted
tests/connectors/test_sqlserver_provider.py::test_scoped_read_without_select_grant_is_rejected
tests/connectors/test_sqlserver_provider.py::test_custom_role_select_on_unapproved_object_is_rejected
tests/connectors/test_sqlserver_provider.py::test_empty_object_allowlist_rejects_any_object_select_grant
tests/connectors/test_sqlserver_provider.py::test_provider_rejects_explicit_server_level_escalation_permission
tests/connectors/test_sqlserver_provider.py::test_database_wide_metadata_and_state_permissions_are_rejected[VIEW DEFINITION]
tests/connectors/test_sqlserver_provider.py::test_database_wide_metadata_and_state_permissions_are_rejected[VIEW DATABASE STATE]
tests/connectors/test_sqlserver_provider.py::test_view_definition_is_permitted_only_for_discoverable_schemas
tests/connectors/test_sqlserver_provider.py::test_metadata_only_identity_can_have_schema_scoped_discovery
tests/connectors/test_sqlserver_provider.py::test_object_metadata_permission_outside_discovery_schema_is_rejected
tests/connectors/test_sqlserver_provider.py::test_inherited_object_metadata_permission_is_allowed_inside_discovery_schema
tests/connectors/test_sqlserver_provider.py::test_exact_object_metadata_grant_allows_discovery_without_schema_wide_access
tests/connectors/test_sqlserver_provider.py::test_object_metadata_grant_is_denied_for_an_unlisted_object
tests/connectors/test_sqlserver_provider.py::test_stale_revision_secret_resolution_fails_before_connect
tests/connectors/test_sqlserver_provider.py::test_provider_fetch_is_incremental_and_enforces_byte_budget
tests/connectors/test_sqlserver_provider.py::test_provider_cancel_interrupts_an_inflight_driver_fetch
tests/connectors/test_sqlserver_provider.py::test_fetch_slot_is_retained_until_cancelled_native_fetch_finishes
tests/connectors/test_sqlserver_provider.py::test_provider_bounds_blocked_connect_and_closes_a_late_connection
tests/connectors/test_sqlserver_provider.py::test_verifier_timeout_defers_connection_close_and_slot_release
tests/discovery/test_catalog.py::test_catalog_page_is_normalized_sorted_and_source_revision_qualified
tests/discovery/test_catalog.py::test_catalog_empty_page_is_absent_and_does_not_claim_unsupported
tests/discovery/test_catalog.py::test_empty_exact_scope_is_absent_but_continuation_is_present
tests/discovery/test_catalog.py::test_catalog_rejects_extra_row_data_or_scope_escape[row0]
tests/discovery/test_catalog.py::test_catalog_rejects_extra_row_data_or_scope_escape[row1]
tests/discovery/test_catalog.py::test_catalog_rejects_object_outside_exact_object_request
tests/discovery/test_catalog.py::test_catalog_rejects_unstable_order_and_duplicate_objects
tests/discovery/test_catalog.py::test_catalog_reuses_global_result_and_page_ceilings
tests/discovery/test_catalog.py::test_catalog_outcomes_keep_unsupported_and_unavailable_distinct
tests/discovery/test_catalog.py::test_catalog_identity_is_stable_versioned_and_fingerprint_sensitive
tests/discovery/test_catalog.py::test_field_identity_is_tenant_source_revision_and_object_scoped
tests/discovery/test_catalog.py::test_catalog_continuation_binds_scope_source_revision_and_selection
tests/discovery/test_fixture_contract.py::test_fixture_declares_explicit_synthetic_schema_objects
tests/discovery/test_fixture_contract.py::test_fixture_grants_are_tenant_specific_and_deny_by_default
tests/discovery/test_fixture_contract.py::test_fixture_distinguishes_missing_null_zero_and_schema_states
tests/discovery/test_fixture_contract.py::test_resource_boundaries_are_explicit_and_payload_cap_is_inclusive
tests/discovery/test_fixture_contract.py::test_fixture_contains_no_customer_data_or_connection_secrets
tests/discovery/test_lineage.py::test_approved_lineage_retains_provenance_and_deduplicates_replay
tests/discovery/test_lineage.py::test_unapproved_mapping_is_not_effective_lineage
tests/discovery/test_lineage.py::test_revision_or_fingerprint_drift_marks_historical_edge_stale
tests/discovery/test_lineage.py::test_omitted_or_unavailable_schema_is_not_confirmed_stale
tests/discovery/test_lineage.py::test_unsupported_and_absent_schema_observations_remain_distinct
tests/discovery/test_lineage.py::test_approved_historical_revision_is_stale_after_child_exists
tests/discovery/test_lineage.py::test_conflicting_duplicate_provenance_is_rejected_not_last_write_wins
tests/discovery/test_lineage.py::test_conflicting_current_schema_facts_are_rejected
tests/discovery/test_lineage.py::test_foreign_tenant_current_revision_evidence_is_denied
tests/discovery/test_lineage.py::test_schema_change_impact_identifies_mapping_without_inference[present-fp2_dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd]
tests/discovery/test_lineage.py::test_schema_change_impact_identifies_mapping_without_inference[absent-None]
tests/discovery/test_lineage.py::test_unknown_schema_observation_preserves_state_without_confirming_impact[unsupported]
tests/discovery/test_lineage.py::test_unknown_schema_observation_preserves_state_without_confirming_impact[unavailable]
tests/discovery/test_lineage.py::test_unchanged_schema_has_no_impact_and_distinct_target_edges_survive
tests/discovery/test_lineage.py::test_invalid_scope_and_observation_fail_even_with_empty_evidence
tests/discovery/test_lineage.py::test_malformed_mapping_evidence_never_creates_effective_lineage[changes0]
tests/discovery/test_lineage.py::test_malformed_mapping_evidence_never_creates_effective_lineage[changes1]
tests/discovery/test_lineage.py::test_malformed_mapping_evidence_never_creates_effective_lineage[changes2]
tests/discovery/test_lineage.py::test_malformed_mapping_evidence_never_creates_effective_lineage[changes3]
tests/discovery/test_lineage.py::test_malformed_mapping_evidence_never_creates_effective_lineage[changes4]
tests/discovery/test_lineage.py::test_malformed_mapping_evidence_never_creates_effective_lineage[changes5]
tests/discovery/test_lineage.py::test_malformed_mapping_evidence_never_creates_effective_lineage[changes6]
tests/discovery/test_lineage.py::test_malformed_mapping_evidence_never_creates_effective_lineage[changes7]
tests/discovery/test_lineage.py::test_malformed_mapping_evidence_never_creates_effective_lineage[changes8]
tests/discovery/test_lineage.py::test_malformed_mapping_evidence_never_creates_effective_lineage[changes9]
tests/discovery/test_lineage.py::test_malformed_current_schema_or_head_evidence_fails_closed[current0-heads0]
tests/discovery/test_lineage.py::test_malformed_current_schema_or_head_evidence_fails_closed[current1-heads1]
tests/discovery/test_lineage.py::test_malformed_current_schema_or_head_evidence_fails_closed[current2-heads2]
tests/discovery/test_lineage.py::test_malformed_current_schema_or_head_evidence_fails_closed[current3-heads3]
tests/discovery/test_lineage.py::test_malformed_current_schema_or_head_evidence_fails_closed[current4-heads4]
tests/discovery/test_lineage.py::test_present_observation_requires_a_fingerprint
tests/discovery/test_lineage.py::test_schema_impact_rejects_non_catalog_ids_and_invalid_revisions[changes0]
tests/discovery/test_lineage.py::test_schema_impact_rejects_non_catalog_ids_and_invalid_revisions[changes1]
tests/discovery/test_lineage.py::test_schema_impact_rejects_non_catalog_ids_and_invalid_revisions[changes2]
tests/discovery/test_lineage.py::test_schema_impact_rejects_non_catalog_ids_and_invalid_revisions[changes3]
tests/discovery/test_lineage.py::test_schema_impact_rejects_non_catalog_ids_and_invalid_revisions[changes4]
tests/discovery/test_lineage.py::test_cross_tenant_evidence_fails_closed_without_disclosing_it
tests/discovery/test_lineage_contract.py::test_lineage_vectors_are_complete_design_cases
tests/discovery/test_lineage_contract.py::test_lineage_vector_ids_and_tenant_names_are_synthetic
tests/discovery/test_mapping.py::test_manual_mapping_starts_as_inactive_tenant_bound_draft_with_atomic_audit
tests/discovery/test_mapping.py::test_manual_create_retry_is_idempotent_and_reused_request_id_conflicts_on_change
tests/discovery/test_mapping.py::test_concurrent_identical_suggestion_request_dispatches_provider_once
tests/discovery/test_mapping.py::test_malformed_repository_snapshot_fails_closed
tests/discovery/test_mapping.py::test_repository_cannot_return_terminal_initial_state_without_decision
tests/discovery/test_mapping.py::test_repository_cannot_return_method_state_mismatch
tests/discovery/test_mapping.py::test_suggestion_metadata_envelope_enforces_field_and_byte_bound
tests/discovery/test_mapping.py::test_create_rejects_repository_revision_that_changes_bound_target
tests/discovery/test_mapping.py::test_create_rejects_repository_revision_with_wrong_creator
tests/discovery/test_mapping.py::test_suggestion_create_validates_full_provenance_returned_by_repository
tests/discovery/test_mapping.py::test_completed_create_receipt_is_checked_against_request_fingerprint
tests/discovery/test_mapping.py::test_malformed_create_lease_fails_closed
tests/discovery/test_mapping.py::test_suggestions_use_only_minimized_metadata_and_remain_untrusted_drafts
tests/discovery/test_mapping.py::test_missing_or_denied_suggest_action_never_dispatches_provider
tests/discovery/test_mapping.py::test_suggestion_rejects_non_catalog_object_type_before_authorization_or_dispatch
tests/discovery/test_mapping.py::test_suggestion_denial_fails_closed_when_required_audit_cannot_be_written
tests/discovery/test_mapping.py::test_suggestion_provider_failure_is_sanitized_and_persists_nothing
tests/discovery/test_mapping.py::test_suggestion_timeout_cancels_provider_and_releases_owned_reservation
tests/discovery/test_mapping.py::test_caller_cancellation_cancels_provider_and_releases_owned_reservation
tests/discovery/test_mapping.py::test_provider_that_ignores_cancel_is_fenced_and_retry_cannot_overlap
tests/discovery/test_mapping.py::test_cancellation_during_target_authorization_releases_reservation
tests/discovery/test_mapping.py::test_cancellation_while_create_reservation_is_acquired_releases_owner_and_skips_provider
tests/discovery/test_mapping.py::test_cancellation_during_atomic_create_settles_receipt_before_retry
tests/discovery/test_mapping.py::test_empty_suggestion_result_is_idempotently_recorded_without_mapping_rows
tests/discovery/test_mapping.py::test_missing_injected_provider_disables_suggestion_without_side_effects
tests/discovery/test_mapping.py::test_target_denial_and_catalog_scope_mismatch_fail_before_persistence
tests/discovery/test_mapping.py::test_schema_fingerprint_mismatch_and_stale_source_fail_closed
tests/discovery/test_mapping.py::test_approval_requires_current_exact_action_grant_and_rechecks_before_cas
tests/discovery/test_mapping.py::test_missing_or_revoked_action_grant_denies_without_mapping_or_audit_mutation
tests/discovery/test_mapping.py::test_decision_rejects_stale_revision_and_foreign_tenant_mapping_lookup
tests/discovery/test_mapping.py::test_same_decision_with_same_token_is_idempotent_and_conflicting_action_fails
tests/discovery/test_mapping.py::test_concurrent_approve_and_reject_with_one_token_has_single_winner
tests/discovery/test_mapping.py::test_tenant_qualified_list_and_history_never_expose_foreign_rows
tests/discovery/test_mapping.py::test_rejection_reason_is_code_only_and_raw_text_is_rejected
tests/discovery/test_mapping.py::test_child_revision_is_immutable_and_does_not_inherit_approval
tests/discovery/test_mapping.py::test_repository_conflict_or_storage_failure_cannot_partially_decide
tests/discovery/test_mapping.py::test_invalid_provider_candidates_fail_as_a_batch_without_partial_records
tests/discovery/test_mapping.py::test_duplicate_suggestion_ids_are_rejected_as_a_batch
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[manual-authorized-approval]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[suggestion-is-untrusted]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[explicit-suggestion-approval]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[edit-creates-child-revision]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[cross-tenant-denied-before-effects]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[role-cannot-decide]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[role-labels-do-not-grant-actions]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[role-revoked-before-commit]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[decision-grant-bound-to-resource-tuple]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[target-missing-or-unauthorized]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[list-and-get-do-not-enumerate-foreign-mappings]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[approval-does-not-inherit-or-bulk-approve]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[replay-after-newer-revision]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[no-rows-or-secrets-to-provider]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[malformed-or-foreign-candidate]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[stale-schema-or-source-revision]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[compare-and-swap-race]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[idempotent-retry-and-conflict]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[transaction-failure-is-atomic]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[audit-and-reason-redaction]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[metadata-size-boundary]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[ambiguous-empty-unsupported-candidate]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[unicode-and-instruction-shaped-label]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[provider-timeout-or-invalid-response]
tests/discovery/test_mapping_contract.py::test_mapping_v1_case_ids_are_unique_and_synthetic
tests/discovery/test_reconciliation.py::test_matching_approved_binding_remains_effective
tests/discovery/test_reconciliation.py::test_missing_and_changed_field_are_non_effective
tests/discovery/test_reconciliation.py::test_partial_catalog_pages_do_not_prove_a_bound_object_missing
tests/discovery/test_reconciliation.py::test_absence_is_bound_to_exact_object_and_cannot_invalidate_another_mapping
tests/discovery/test_reconciliation.py::test_ambiguous_and_single_replacement_are_never_selected
tests/discovery/test_reconciliation.py::test_unavailable_preserves_effectiveness_and_is_not_missing
tests/discovery/test_reconciliation.py::test_scope_mismatch_fails_closed_and_staleness_does_not_clear_on_reappearance
tests/discovery/test_reconciliation.py::test_candidate_ids_must_be_exact_and_belong_to_bound_object
tests/discovery/test_reconciliation.py::test_current_unapproved_binding_is_not_effective_and_field_states_stay_distinct
tests/discovery/test_reconciliation.py::test_malformed_page_state_combination_is_rejected
tests/discovery/test_reconciliation_contract.py::test_reconciliation_vectors_are_complete_design_cases
tests/discovery/test_reconciliation_contract.py::test_reconciliation_vector_ids_and_tenant_names_are_synthetic
tests/discovery/test_synthetic_workflow.py::test_discovery_suggestion_approval_reconciliation_and_lineage_provenance
tests/discovery/test_synthetic_workflow.py::test_cross_tenant_suggestion_attempt_does_not_dispatch_or_create_success
tests/discovery/test_synthetic_workflow.py::test_unavailable_absent_null_and_numeric_zero_keep_distinct_states
tests/discovery/test_workflow_contract.py::test_workflow_vectors_are_complete_design_cases
tests/discovery/test_workflow_contract.py::test_workflow_vector_ids_and_tenant_names_are_synthetic
tests/test_metadata_migrations.py::test_migration_from_empty_database_creates_versioned_tenant_schema
tests/test_metadata_migrations.py::test_dashboard_metadata_tables_have_forced_rls_and_append_only_app_grants
tests/test_metadata_migrations.py::test_downgrade_removes_only_the_owned_metadata_schema
tests/test_metadata_migrations.py::test_runtime_login_cannot_run_migrations
tests/test_metadata_migrations.py::test_runtime_role_sees_only_current_tenant_and_fails_closed_without_context
tests/test_metadata_migrations.py::test_runtime_role_cannot_write_across_tenants
tests/test_metadata_migrations.py::test_runtime_role_cannot_manage_schema_or_mutate_audit_history
tests/test_metadata_migrations.py::test_dashboard_adapter_round_trips_layout_history_in_tenant_metadata
tests/test_metadata_migrations.py::test_dashboard_adapter_compare_and_swap_allows_exactly_one_concurrent_edit
tests/test_metadata_migrations.py::test_dashboard_adapter_enforces_rls_and_hides_another_tenant_dashboard

==================================== ERRORS ====================================
_________________ ERROR collecting tests/test_api_contract.py __________________
ImportError while importing test module '/tmp/w08-worker1/tests/test_api_contract.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
tests/test_api_contract.py:8: in <module>
    from dashboard_api.main import create_app
src/dashboard_api/main.py:10: in <module>
    from starlette.types import RequestResponseEndpoint
E   ImportError: cannot import name 'RequestResponseEndpoint' from 'starlette.types' (/tmp/w08-worker1-venv/lib/python3.12/site-packages/starlette/types.py)
=============================== warnings summary ===============================
tests/test_metadata_migrations.py:42
  /tmp/w08-worker1/tests/test_metadata_migrations.py:42: PytestCollectionWarning: cannot collect test class 'TestDatabase' because it has a __init__ constructor (from: tests/test_metadata_migrations.py)
    @dataclass(frozen=True)

../w08-worker1-venv/lib/python3.12/site-packages/starlette/testclient.py:37
  /tmp/w08-worker1-venv/lib/python3.12/site-packages/starlette/testclient.py:37: DeprecationWarning: The anyio.abc.BlockingPortal alias is deprecated, use anyio.from_thread.BlockingPortal instead.
    _PortalFactoryType = typing.Callable[[], typing.ContextManager[anyio.abc.BlockingPortal]]

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ============================
ERROR tests/test_api_contract.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
280 tests collected, 1 error in 0.76s
~~~~

## `worker1.log`

~~~~text
W08 Worker 1 execution evidence
revision=a105264fa7ecf78b91924e8a1b5f737e63eba58b
git_status=## HEAD (no branch)
?? src/dashboard_api.egg-info/
python=Python 3.12.14
pytest=pytest 8.3.5
uv=uv 0.13.9 (x86_64-unknown-linux-gnu)
docker_client=Docker version 29.9.2, build a82e528
docker_compose=Docker Compose version v2.40.3
docker_daemon=29.9.2
dependency_versions:
command=env -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL -u DASHBOARD_TEST_ALLOW_SCHEMA_RESET PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest tests/connectors tests/discovery tests/test_metadata_migrations.py tests/test_api_contract.py -ra --junitxml=/workspace/work/w08-evidence/worker1.xml
start_utc=2026-12-06T17:44:20Z
============================= test session starts ==============================
platform linux -- Python 3.12.14, pytest-8.3.5, pluggy-1.7.0
rootdir: /tmp/w08-worker1
configfile: pyproject.toml
plugins: anyio-4.16.0
collected 280 items / 1 error

==================================== ERRORS ====================================
_________________ ERROR collecting tests/test_api_contract.py __________________
ImportError while importing test module '/tmp/w08-worker1/tests/test_api_contract.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
tests/test_api_contract.py:8: in <module>
    from dashboard_api.main import create_app
src/dashboard_api/main.py:10: in <module>
    from starlette.types import RequestResponseEndpoint
E   ImportError: cannot import name 'RequestResponseEndpoint' from 'starlette.types' (/tmp/w08-worker1-venv/lib/python3.12/site-packages/starlette/types.py)
=============================== warnings summary ===============================
tests/test_metadata_migrations.py:42
  /tmp/w08-worker1/tests/test_metadata_migrations.py:42: PytestCollectionWarning: cannot collect test class 'TestDatabase' because it has a __init__ constructor (from: tests/test_metadata_migrations.py)
    @dataclass(frozen=True)

../w08-worker1-venv/lib/python3.12/site-packages/starlette/testclient.py:37
  /tmp/w08-worker1-venv/lib/python3.12/site-packages/starlette/testclient.py:37: DeprecationWarning: The anyio.abc.BlockingPortal alias is deprecated, use anyio.from_thread.BlockingPortal instead.
    _PortalFactoryType = typing.Callable[[], typing.ContextManager[anyio.abc.BlockingPortal]]

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
--------- generated xml file: /workspace/work/w08-evidence/worker1.xml ---------
=========================== short test summary info ============================
ERROR tests/test_api_contract.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
========================= 2 warnings, 1 error in 1.02s =========================
end_utc=2026-12-06T17:44:22Z
exit_code=2
duration_seconds=1.421010229

uv_resolved_versions:
alembic==1.20.1
annotated-types==0.8.0
anyio==4.16.0
certifi==2026.11.20
click==8.5.1
-e file:///tmp/w08-worker1
fastapi==0.115.12
greenlet==3.5.6
h11==0.16.0
httpcore==1.0.9
httpx==0.28.1
idna==3.21
iniconfig==2.3.1
mako==1.4.3
markupsafe==3.0.4
packaging==26.4
pluggy==1.7.0
psycopg==3.3.9
psycopg-binary==3.3.9
pydantic==2.14.4
pydantic-core==2.50.5
pydantic-settings==2.8.1
pytest==8.3.5
python-dotenv==1.2.4
sqlalchemy==2.0.59
starlette==0.46.2
typing-extensions==4.16.0
typing-inspection==0.4.5
uvicorn==0.34.0
environment_note=python -m pip unavailable inside uv venv; dependency versions retrieved via uv pip freeze
~~~~

## `worker1-feasible.log`

~~~~text
W08 Worker 1 feasible execution evidence
revision=a105264fa7ecf78b91924e8a1b5f737e63eba58b
git_status=## HEAD (no branch)
python=Python 3.12.14
pytest=pytest 8.3.5
uv=uv 0.13.9 (x86_64-unknown-linux-gnu)
command=env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-feasible.xml tests/connectors tests/discovery tests/test_metadata_migrations.py
start_utc=2026-12-06T17:47:27Z
.....................................F.F.F............................F. [ 25%]
..................F..................................................... [ 51%]
.............................................F..
=================================== FAILURES ===================================
_________ test_row_query_builder_rejects_unlisted_or_injected_operator _________

    def test_row_query_builder_rejects_unlisted_or_injected_operator() -> None:
        with pytest.raises(ValidationError):
            RowFilter(column="status", operator="= %s OR 1=1 --", value="open")
>       with pytest.raises(ValidationError):
E       Failed: DID NOT RAISE <class 'pydantic_core._pydantic_core.ValidationError'>

tests/connectors/test_postgresql.py:376: Failed
_________ test_row_result_pagination_respects_page_and_total_row_caps __________

    def test_row_result_pagination_respects_page_and_total_row_caps() -> None:
        rows = [(1, "a"), (2, "b"), (3, "c"), (4, "d")]
    
        class RowConnection(FakeConnection):
            async def execute(self, query: str, params=()):
                self.calls.append((query, tuple(params)))
                if query.startswith('SELECT "id", "label"'):
                    return FakeCursor(description=("id", "label"), rows=rows)
                return FakeCursor()
    
        connection = RowConnection()
        connector, _, _ = make_row_connector(connection)
        request = RowReadRequest(table_name="orders", columns=("id", "label"))
    
        first = run(
            read_page(connector,
                SOURCE,
                query=request,
                page_token=None,
                limits=ConnectorLimits(page_size=2, max_rows=3),
            )
        )
        assert first.row_count == 2
        assert first.next_page_token == "2"
        assert connection.calls[-1][1] == (3, 0)
    
>       second = run(
            read_page(connector,
                SOURCE,
                query=request,
                page_token=first.next_page_token,
                limits=ConnectorLimits(page_size=2, max_rows=3),
            )
        )

tests/connectors/test_postgresql.py:446: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
tests/connectors/test_postgresql.py:56: in run
    return asyncio.run(coroutine)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
src/dashboard_api/connectors/postgresql.py:316: in read_page
    return await self._read_from_connection(
src/dashboard_api/connectors/postgresql.py:515: in _read_from_connection
    return await self._make_result(
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    @staticmethod
    async def _make_result(
        *,
        cursor: AsyncCursor,
        fetch_count: int,
        page_rows: int,
        offset: int,
        row_ceiling: int,
        limits: ConnectorLimits,
        metadata_supported_objects: frozenset[tuple[str, str]] | None = None,
    ) -> OperationResult:
        names = tuple(column.name for column in (cursor.description or ()))
        rows: list[dict[str, Any]] = []
        result_bytes = 2  # Empty JSON array delimiters.
        has_more = False
        for _ in range(fetch_count):
            batch = await cursor.fetchmany(1)
            if not batch:
                break
            if len(batch) != 1:
                raise ConnectorError(ConnectorErrorCode.INTERNAL)
            if len(rows) == page_rows:
                has_more = True
                break
            row = dict(zip(names, batch[0], strict=True))
            if metadata_supported_objects is not None:
                row["row_query_supported"] = (
                    row.get("schema_name"), row.get("object_name")
                ) in metadata_supported_objects
                row["logical_type"] = _normalize_postgres_type(str(row.get("native_type", "")))
                row = MetadataColumn.model_validate(row).model_dump()
            serialized_row = json.dumps(row, ensure_ascii=False, separators=(",", ":"), default=str)
            result_bytes += len(serialized_row.encode("utf-8")) + (1 if rows else 0)
            # Stop immediately when the serialized page would cross the byte
            # ceiling instead of buffering the rest of the source result.
            if result_bytes > limits.max_result_bytes:
                raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
            rows.append(row)
        if has_more and offset + len(rows) >= row_ceiling:
>           raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
E           dashboard_api.connectors.contract.ConnectorError: CONNECTOR_RESULT_LIMIT_EXCEEDED

src/dashboard_api/connectors/postgresql.py:578: ConnectorError

During handling of the above exception, another exception occurred:

self = <contextlib._GeneratorContextManager object at 0x7f61cd6aac90>
typ = <class 'dashboard_api.connectors.contract.ConnectorError'>
value = ConnectorError(code=<ConnectorErrorCode.RESULT_LIMIT_EXCEEDED: 'CONNECTOR_RESULT_LIMIT_EXCEEDED'>, retryable=False, details={})
traceback = <traceback object at 0x7f61cd5a9fc0>

    def __exit__(self, typ, value, traceback):
        if typ is None:
            try:
                next(self.gen)
            except StopIteration:
                return False
            else:
                try:
                    raise RuntimeError("generator didn't stop")
                finally:
                    self.gen.close()
        else:
            if value is None:
                # Need to force instantiation so we can reliably
                # tell if we get the same exception back
                value = typ()
            try:
                self.gen.throw(value)
            except StopIteration as exc:
                # Suppress StopIteration *unless* it's the same exception that
                # was passed to throw().  This prevents a StopIteration
                # raised inside the "with" statement from being suppressed.
                return exc is not value
            except RuntimeError as exc:
                # Don't re-raise the passed in exception. (issue27122)
                if exc is value:
                    exc.__traceback__ = traceback
                    return False
                # Avoid suppressing if a StopIteration exception
                # was passed to throw() and later wrapped into a RuntimeError
                # (see PEP 479 for sync generators; async generators also
                # have this behavior). But do this only if the exception wrapped
                # by the RuntimeError is actually Stop(Async)Iteration (see
                # issue29692).
                if (
                    isinstance(value, StopIteration)
                    and exc.__cause__ is value
                ):
                    value.__traceback__ = traceback
                    return False
                raise
            except BaseException as exc:
                # only re-raise if it's *not* the exception that was
                # passed to throw(), because __exit__() must not raise
                # an exception unless __exit__() itself failed.  But throw()
                # has to raise the exception to signal propagation, so this
                # fixes the impedance mismatch between the throw() protocol
                # and the __exit__() protocol.
                if exc is not value:
                    raise
>               exc.__traceback__ = traceback
E               dataclasses.FrozenInstanceError: cannot assign to field '__traceback__'

/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/contextlib.py:191: FrozenInstanceError
_______________ test_pagination_is_bounded_to_global_row_ceiling _______________

    def test_pagination_is_bounded_to_global_row_ceiling() -> None:
        rows = [("public", "t", "table", f"c{i}", i + 1, "text", True) for i in range(4)]
        connection = FakeConnection(rows=rows)
        connector, _, _ = make_connector(connection)
    
>       result = run(
            read_page(connector,
                SOURCE,
                query=MetadataRequest(),
                page_token="2",
                limits=ConnectorLimits(max_rows=4, page_size=2),
            )
        )

tests/connectors/test_postgresql.py:490: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
tests/connectors/test_postgresql.py:56: in run
    return asyncio.run(coroutine)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
src/dashboard_api/connectors/postgresql.py:316: in read_page
    return await self._read_from_connection(
src/dashboard_api/connectors/postgresql.py:529: in _read_from_connection
    return await self._make_result(
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    @staticmethod
    async def _make_result(
        *,
        cursor: AsyncCursor,
        fetch_count: int,
        page_rows: int,
        offset: int,
        row_ceiling: int,
        limits: ConnectorLimits,
        metadata_supported_objects: frozenset[tuple[str, str]] | None = None,
    ) -> OperationResult:
        names = tuple(column.name for column in (cursor.description or ()))
        rows: list[dict[str, Any]] = []
        result_bytes = 2  # Empty JSON array delimiters.
        has_more = False
        for _ in range(fetch_count):
            batch = await cursor.fetchmany(1)
            if not batch:
                break
            if len(batch) != 1:
                raise ConnectorError(ConnectorErrorCode.INTERNAL)
            if len(rows) == page_rows:
                has_more = True
                break
            row = dict(zip(names, batch[0], strict=True))
            if metadata_supported_objects is not None:
                row["row_query_supported"] = (
                    row.get("schema_name"), row.get("object_name")
                ) in metadata_supported_objects
                row["logical_type"] = _normalize_postgres_type(str(row.get("native_type", "")))
                row = MetadataColumn.model_validate(row).model_dump()
            serialized_row = json.dumps(row, ensure_ascii=False, separators=(",", ":"), default=str)
            result_bytes += len(serialized_row.encode("utf-8")) + (1 if rows else 0)
            # Stop immediately when the serialized page would cross the byte
            # ceiling instead of buffering the rest of the source result.
            if result_bytes > limits.max_result_bytes:
                raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
            rows.append(row)
        if has_more and offset + len(rows) >= row_ceiling:
>           raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
E           dashboard_api.connectors.contract.ConnectorError: CONNECTOR_RESULT_LIMIT_EXCEEDED

src/dashboard_api/connectors/postgresql.py:578: ConnectorError

During handling of the above exception, another exception occurred:

self = <contextlib._GeneratorContextManager object at 0x7f61cd529790>
typ = <class 'dashboard_api.connectors.contract.ConnectorError'>
value = ConnectorError(code=<ConnectorErrorCode.RESULT_LIMIT_EXCEEDED: 'CONNECTOR_RESULT_LIMIT_EXCEEDED'>, retryable=False, details={})
traceback = <traceback object at 0x7f61cd5bf600>

    def __exit__(self, typ, value, traceback):
        if typ is None:
            try:
                next(self.gen)
            except StopIteration:
                return False
            else:
                try:
                    raise RuntimeError("generator didn't stop")
                finally:
                    self.gen.close()
        else:
            if value is None:
                # Need to force instantiation so we can reliably
                # tell if we get the same exception back
                value = typ()
            try:
                self.gen.throw(value)
            except StopIteration as exc:
                # Suppress StopIteration *unless* it's the same exception that
                # was passed to throw().  This prevents a StopIteration
                # raised inside the "with" statement from being suppressed.
                return exc is not value
            except RuntimeError as exc:
                # Don't re-raise the passed in exception. (issue27122)
                if exc is value:
                    exc.__traceback__ = traceback
                    return False
                # Avoid suppressing if a StopIteration exception
                # was passed to throw() and later wrapped into a RuntimeError
                # (see PEP 479 for sync generators; async generators also
                # have this behavior). But do this only if the exception wrapped
                # by the RuntimeError is actually Stop(Async)Iteration (see
                # issue29692).
                if (
                    isinstance(value, StopIteration)
                    and exc.__cause__ is value
                ):
                    value.__traceback__ = traceback
                    return False
                raise
            except BaseException as exc:
                # only re-raise if it's *not* the exception that was
                # passed to throw(), because __exit__() must not raise
                # an exception unless __exit__() itself failed.  But throw()
                # has to raise the exception to signal propagation, so this
                # fixes the impedance mismatch between the throw() protocol
                # and the __exit__() protocol.
                if exc is not value:
                    raise
>               exc.__traceback__ = traceback
E               dataclasses.FrozenInstanceError: cannot assign to field '__traceback__'

/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/contextlib.py:191: FrozenInstanceError
___________ test_stale_revision_conflict_does_not_append_audit_event ___________

    def test_stale_revision_conflict_does_not_append_audit_event() -> None:
        store, _, lifecycle = make_lifecycle()
        created = run(lifecycle.create(scope=scope(), identity=identity()))
        stored = store.configurations[(TENANT_A, "synthetic-source")]
        store.configurations[(TENANT_A, "synthetic-source")] = SourceConfiguration(
            tenant_id=TENANT_A, identity=stored.identity, revision=created.revision + 1
        )
        event_count = len(store.events)
    
>       with pytest.raises(SourceRevisionConflict):
E       Failed: DID NOT RAISE <class 'dashboard_api.connectors.source_lifecycle.SourceRevisionConflict'>

tests/connectors/test_source_lifecycle.py:268: Failed
__________ test_discovery_reads_metadata_only_for_allowlisted_objects __________

    def test_discovery_reads_metadata_only_for_allowlisted_objects() -> None:
        session = FakeSession(
            [{
                "schema_name": "sales", "object_name": "orders", "object_type": "table",
                "column_name": "order_id", "native_type": "int", "nullable": False,
                "ordinal_position": 1,
            }]
        )
        adapter = make_adapter(session)
    
>       metadata = run(
            adapter.read_page(
                source(), scope=SCOPE, source_revision=SOURCE_REVISION,
                query=MetadataDiscoveryRequest(schema_name="sales", object_name="orders"),
                page_token=None, limits=ConnectorLimits()
            )
        )

tests/connectors/test_sqlserver.py:337: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
tests/connectors/test_sqlserver.py:31: in run
    return asyncio.run(coroutine)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
src/dashboard_api/connectors/sqlserver.py:192: in read_page
    return await self.discover_columns(
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

self = <dashboard_api.connectors.sqlserver.SqlServerAdapter object at 0x7f61cd490b30>
source = SourceIdentity(source_id='synthetic-sqlserver', engine='sqlserver', secret_ref='secret://synthetic/sqlserver', read_only=True)

    async def discover_columns(
        self,
        source: SourceIdentity,
        *,
        scope: TenantScope,
        source_revision: int,
        request: MetadataDiscoveryRequest,
        page_token: str | None,
        limits: ConnectorLimits,
    ) -> OperationResult:
        """Return normalized catalog columns under an explicit server-owned scope."""
    
        validate_read_context(
            source,
            scope=scope,
            source_revision=source_revision,
            engine="sqlserver",
            engine_mismatch_code=ConnectorErrorCode.INVALID_REQUEST,
        )
        try:
            limits = validate_connector_limits(limits)
        except ValueError:
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST) from None
        if not isinstance(request, MetadataDiscoveryRequest):
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
        schema_name = request.schema_name
        object_name = request.object_name
        _validate_identifier_or_error(schema_name)
        if object_name is not None:
            _validate_identifier_or_error(object_name)
        schema_grant = schema_name in self._allowed_discovery_schemas
        object_grant = object_name is not None and (schema_name, object_name) in self._allowed_discovery_objects
        if not schema_grant and not object_grant:
>           raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED)
E           dashboard_api.connectors.contract.ConnectorError: CONNECTOR_PERMISSION_DENIED

src/dashboard_api/connectors/sqlserver.py:315: ConnectorError

During handling of the above exception, another exception occurred:

self = <contextlib._GeneratorContextManager object at 0x7f61cd490b60>
typ = <class 'dashboard_api.connectors.contract.ConnectorError'>
value = ConnectorError(code=<ConnectorErrorCode.PERMISSION_DENIED: 'CONNECTOR_PERMISSION_DENIED'>, retryable=False, details={})
traceback = <traceback object at 0x7f61cd4d96c0>

    def __exit__(self, typ, value, traceback):
        if typ is None:
            try:
                next(self.gen)
            except StopIteration:
                return False
            else:
                try:
                    raise RuntimeError("generator didn't stop")
                finally:
                    self.gen.close()
        else:
            if value is None:
                # Need to force instantiation so we can reliably
                # tell if we get the same exception back
                value = typ()
            try:
                self.gen.throw(value)
            except StopIteration as exc:
                # Suppress StopIteration *unless* it's the same exception that
                # was passed to throw().  This prevents a StopIteration
                # raised inside the "with" statement from being suppressed.
                return exc is not value
            except RuntimeError as exc:
                # Don't re-raise the passed in exception. (issue27122)
                if exc is value:
                    exc.__traceback__ = traceback
                    return False
                # Avoid suppressing if a StopIteration exception
                # was passed to throw() and later wrapped into a RuntimeError
                # (see PEP 479 for sync generators; async generators also
                # have this behavior). But do this only if the exception wrapped
                # by the RuntimeError is actually Stop(Async)Iteration (see
                # issue29692).
                if (
                    isinstance(value, StopIteration)
                    and exc.__cause__ is value
                ):
                    value.__traceback__ = traceback
                    return False
                raise
            except BaseException as exc:
                # only re-raise if it's *not* the exception that was
                # passed to throw(), because __exit__() must not raise
                # an exception unless __exit__() itself failed.  But throw()
                # has to raise the exception to signal propagation, so this
                # fixes the impedance mismatch between the throw() protocol
                # and the __exit__() protocol.
                if exc is not value:
                    raise
>               exc.__traceback__ = traceback
E               dataclasses.FrozenInstanceError: cannot assign to field '__traceback__'

/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/contextlib.py:191: FrozenInstanceError
____________ test_lineage_vector_ids_and_tenant_names_are_synthetic ____________

    def test_lineage_vector_ids_and_tenant_names_are_synthetic() -> None:
        ids = [case.case_id for case in CASES]
        assert len(ids) == len(set(ids))
        allowed_tenants = {"tenant-alpha", "tenant-beta"}
        for case in CASES:
            context = " ".join((case.setup, case.action, case.expected, case.security_boundary))
>           assert set(re.findall(r"\btenant-[a-z]+\b", context)) <= allowed_tenants
E           AssertionError: assert {'tenant-alph...nt-qualified'} <= {'tenant-alph...'tenant-beta'}
E             
E             Extra items in the left set:
E             'tenant-qualified'

tests/discovery/test_lineage_contract.py:126: AssertionError
=============================== warnings summary ===============================
tests/test_metadata_migrations.py:42
  /tmp/w08-worker1/tests/test_metadata_migrations.py:42: PytestCollectionWarning: cannot collect test class 'TestDatabase' because it has a __init__ constructor (from: tests/test_metadata_migrations.py)
    @dataclass(frozen=True)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
---- generated xml file: /workspace/work/w08-evidence/worker1-feasible.xml -----
=========================== short test summary info ============================
FAILED tests/connectors/test_postgresql.py::test_row_query_builder_rejects_unlisted_or_injected_operator
FAILED tests/connectors/test_postgresql.py::test_row_result_pagination_respects_page_and_total_row_caps
FAILED tests/connectors/test_postgresql.py::test_pagination_is_bounded_to_global_row_ceiling
FAILED tests/connectors/test_source_lifecycle.py::test_stale_revision_conflict_does_not_append_audit_event
FAILED tests/connectors/test_sqlserver.py::test_discovery_reads_metadata_only_for_allowlisted_objects
FAILED tests/discovery/test_lineage_contract.py::test_lineage_vector_ids_and_tenant_names_are_synthetic
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!! KeyboardInterrupt !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:123: KeyboardInterrupt
(to show a full traceback on KeyboardInterrupt use --full-trace)
6 failed, 186 passed, 1 warning in 494.85s (0:08:14)
Task exception was never retrieved
future: <Task finished name='Task-577' coro=<MappingService.create_suggestion_drafts() done, defined at /tmp/w08-worker1/src/dashboard_api/discovery/mapping.py:526> exception=MappingServiceError('MAPPING_SUGGESTION_UNAVAILABLE')>
Traceback (most recent call last):
  File "/tmp/w08-worker1/src/dashboard_api/discovery/mapping.py", line 683, in create_suggestion_drafts
    raise MappingServiceError(MappingErrorCode.PROVIDER_FAILED) from None
dashboard_api.discovery.mapping.MappingServiceError: MAPPING_SUGGESTION_UNAVAILABLE
end_utc=2026-12-06T17:55:43Z
exit_code=2
duration_seconds=495.284405622
~~~~

## `worker1-remaining.log`

~~~~text
W08 Worker 1 remaining test IDs; one process per ID; 30s external per-case timeout; 300s overall cap
revision=a105264fa7ecf78b91924e8a1b5f737e63eba58b
manifest=/workspace/work/w08-evidence/worker1-remaining-ids.txt
manifest_count=87
migration_urls=unset
overall_start_utc=2026-12-06T17:58:27Z

START 1/87 utc=2026-12-06T17:58:27Z test_id=tests/discovery/test_mapping.py::test_malformed_repository_snapshot_fails_closed
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/001.xml tests/discovery/test_mapping.py::test_malformed_repository_snapshot_fails_closed
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/001.xml -
1 passed in 0.14s
END 1/87 utc=2026-12-06T17:58:28Z exit_code=0 duration_seconds=0.547 status=PASS cause=

START 2/87 utc=2026-12-06T17:58:28Z test_id=tests/discovery/test_mapping.py::test_repository_cannot_return_terminal_initial_state_without_decision
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/002.xml tests/discovery/test_mapping.py::test_repository_cannot_return_terminal_initial_state_without_decision
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/002.xml -
1 passed in 0.10s
END 2/87 utc=2026-12-06T17:58:28Z exit_code=0 duration_seconds=0.376 status=PASS cause=

START 3/87 utc=2026-12-06T17:58:28Z test_id=tests/discovery/test_mapping.py::test_repository_cannot_return_method_state_mismatch
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/003.xml tests/discovery/test_mapping.py::test_repository_cannot_return_method_state_mismatch
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/003.xml -
1 passed in 0.11s
END 3/87 utc=2026-12-06T17:58:29Z exit_code=0 duration_seconds=0.474 status=PASS cause=

START 4/87 utc=2026-12-06T17:58:29Z test_id=tests/discovery/test_mapping.py::test_suggestion_metadata_envelope_enforces_field_and_byte_bound
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/004.xml tests/discovery/test_mapping.py::test_suggestion_metadata_envelope_enforces_field_and_byte_bound
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/004.xml -
1 passed in 0.09s
END 4/87 utc=2026-12-06T17:58:29Z exit_code=0 duration_seconds=0.360 status=PASS cause=

START 5/87 utc=2026-12-06T17:58:29Z test_id=tests/discovery/test_mapping.py::test_create_rejects_repository_revision_that_changes_bound_target
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/005.xml tests/discovery/test_mapping.py::test_create_rejects_repository_revision_that_changes_bound_target
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/005.xml -
1 passed in 0.10s
END 5/87 utc=2026-12-06T17:58:29Z exit_code=0 duration_seconds=0.363 status=PASS cause=

START 6/87 utc=2026-12-06T17:58:29Z test_id=tests/discovery/test_mapping.py::test_create_rejects_repository_revision_with_wrong_creator
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/006.xml tests/discovery/test_mapping.py::test_create_rejects_repository_revision_with_wrong_creator
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/006.xml -
1 passed in 0.11s
END 6/87 utc=2026-12-06T17:58:30Z exit_code=0 duration_seconds=0.465 status=PASS cause=

START 7/87 utc=2026-12-06T17:58:30Z test_id=tests/discovery/test_mapping.py::test_suggestion_create_validates_full_provenance_returned_by_repository
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/007.xml tests/discovery/test_mapping.py::test_suggestion_create_validates_full_provenance_returned_by_repository
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/007.xml -
1 passed in 0.10s
END 7/87 utc=2026-12-06T17:58:30Z exit_code=0 duration_seconds=0.377 status=PASS cause=

START 8/87 utc=2026-12-06T17:58:30Z test_id=tests/discovery/test_mapping.py::test_completed_create_receipt_is_checked_against_request_fingerprint
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/008.xml tests/discovery/test_mapping.py::test_completed_create_receipt_is_checked_against_request_fingerprint
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/008.xml -
1 passed in 0.12s
END 8/87 utc=2026-12-06T17:58:31Z exit_code=0 duration_seconds=0.387 status=PASS cause=

START 9/87 utc=2026-12-06T17:58:31Z test_id=tests/discovery/test_mapping.py::test_malformed_create_lease_fails_closed
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/009.xml tests/discovery/test_mapping.py::test_malformed_create_lease_fails_closed
F                                                                        [100%]
=================================== FAILURES ===================================
___________________ test_malformed_create_lease_fails_closed ___________________

    def test_malformed_create_lease_fails_closed():
        for expiry in (
            datetime(2099, 1, 1),
            NOW + timedelta(seconds=301),
            NOW - timedelta(seconds=1),
        ):
            class MalformedLeaseRepository(MemoryMappingRepository):
                async def reserve_create_request(self, **kwargs):
                    reservation = await super().reserve_create_request(**kwargs)
                    return replace(reservation, lease_expires_at=expiry)
    
            service, _, _, _, _ = make_service(repository=MalformedLeaseRepository())
            with pytest.raises(MappingServiceError) as failure:
                create_manual(service)
            assert failure.value.code is MappingErrorCode.PERSISTENCE_FAILED
    
        with pytest.raises(MappingServiceError) as conflict:
            create_manual(service, target_id=TARGET_B)
        assert conflict.value.code is MappingErrorCode.CONFLICT
>       assert len(repository.rows) == 1
E       NameError: name 'repository' is not defined

tests/discovery/test_mapping.py:601: NameError
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/009.xml -
=========================== short test summary info ============================
FAILED tests/discovery/test_mapping.py::test_malformed_create_lease_fails_closed
1 failed in 0.13s
END 9/87 utc=2026-12-06T17:58:31Z exit_code=1 duration_seconds=0.402 status=FAIL cause=NameError: name 'repository' is not defined

START 10/87 utc=2026-12-06T17:58:31Z test_id=tests/discovery/test_mapping.py::test_suggestions_use_only_minimized_metadata_and_remain_untrusted_drafts
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/010.xml tests/discovery/test_mapping.py::test_suggestions_use_only_minimized_metadata_and_remain_untrusted_drafts
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/010.xml -
1 passed in 0.10s
END 10/87 utc=2026-12-06T17:58:31Z exit_code=0 duration_seconds=0.382 status=PASS cause=

START 11/87 utc=2026-12-06T17:58:31Z test_id=tests/discovery/test_mapping.py::test_missing_or_denied_suggest_action_never_dispatches_provider
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/011.xml tests/discovery/test_mapping.py::test_missing_or_denied_suggest_action_never_dispatches_provider
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/011.xml -
1 passed in 0.10s
END 11/87 utc=2026-12-06T17:58:32Z exit_code=0 duration_seconds=0.369 status=PASS cause=

START 12/87 utc=2026-12-06T17:58:32Z test_id=tests/discovery/test_mapping.py::test_suggestion_rejects_non_catalog_object_type_before_authorization_or_dispatch
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/012.xml tests/discovery/test_mapping.py::test_suggestion_rejects_non_catalog_object_type_before_authorization_or_dispatch
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/012.xml -
1 passed in 0.10s
END 12/87 utc=2026-12-06T17:58:32Z exit_code=0 duration_seconds=0.399 status=PASS cause=

START 13/87 utc=2026-12-06T17:58:32Z test_id=tests/discovery/test_mapping.py::test_suggestion_denial_fails_closed_when_required_audit_cannot_be_written
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/013.xml tests/discovery/test_mapping.py::test_suggestion_denial_fails_closed_when_required_audit_cannot_be_written
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/013.xml -
1 passed in 0.09s
END 13/87 utc=2026-12-06T17:58:33Z exit_code=0 duration_seconds=0.369 status=PASS cause=

START 14/87 utc=2026-12-06T17:58:33Z test_id=tests/discovery/test_mapping.py::test_suggestion_provider_failure_is_sanitized_and_persists_nothing
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/014.xml tests/discovery/test_mapping.py::test_suggestion_provider_failure_is_sanitized_and_persists_nothing
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/014.xml -
1 passed in 0.10s
END 14/87 utc=2026-12-06T17:58:33Z exit_code=0 duration_seconds=0.391 status=PASS cause=

START 15/87 utc=2026-12-06T17:58:33Z test_id=tests/discovery/test_mapping.py::test_suggestion_timeout_cancels_provider_and_releases_owned_reservation
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/015.xml tests/discovery/test_mapping.py::test_suggestion_timeout_cancels_provider_and_releases_owned_reservation
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/015.xml -
1 passed in 0.10s
END 15/87 utc=2026-12-06T17:58:33Z exit_code=0 duration_seconds=0.379 status=PASS cause=

START 16/87 utc=2026-12-06T17:58:33Z test_id=tests/discovery/test_mapping.py::test_caller_cancellation_cancels_provider_and_releases_owned_reservation
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/016.xml tests/discovery/test_mapping.py::test_caller_cancellation_cancels_provider_and_releases_owned_reservation
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/016.xml -
1 passed in 0.10s
END 16/87 utc=2026-12-06T17:58:34Z exit_code=0 duration_seconds=0.374 status=PASS cause=

START 17/87 utc=2026-12-06T17:58:34Z test_id=tests/discovery/test_mapping.py::test_provider_that_ignores_cancel_is_fenced_and_retry_cannot_overlap
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/017.xml tests/discovery/test_mapping.py::test_provider_that_ignores_cancel_is_fenced_and_retry_cannot_overlap
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/017.xml -
1 passed in 0.12s
END 17/87 utc=2026-12-06T17:58:34Z exit_code=0 duration_seconds=0.418 status=PASS cause=

START 18/87 utc=2026-12-06T17:58:34Z test_id=tests/discovery/test_mapping.py::test_cancellation_during_target_authorization_releases_reservation
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/018.xml tests/discovery/test_mapping.py::test_cancellation_during_target_authorization_releases_reservation
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/018.xml -
1 passed in 0.09s
END 18/87 utc=2026-12-06T17:58:34Z exit_code=0 duration_seconds=0.372 status=PASS cause=

START 19/87 utc=2026-12-06T17:58:34Z test_id=tests/discovery/test_mapping.py::test_cancellation_while_create_reservation_is_acquired_releases_owner_and_skips_provider
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/019.xml tests/discovery/test_mapping.py::test_cancellation_while_create_reservation_is_acquired_releases_owner_and_skips_provider
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/019.xml -
1 passed in 0.09s
END 19/87 utc=2026-12-06T17:58:35Z exit_code=0 duration_seconds=0.375 status=PASS cause=

START 20/87 utc=2026-12-06T17:58:35Z test_id=tests/discovery/test_mapping.py::test_cancellation_during_atomic_create_settles_receipt_before_retry
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/020.xml tests/discovery/test_mapping.py::test_cancellation_during_atomic_create_settles_receipt_before_retry
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/020.xml -
1 passed in 0.10s
END 20/87 utc=2026-12-06T17:58:35Z exit_code=0 duration_seconds=0.404 status=PASS cause=

START 21/87 utc=2026-12-06T17:58:35Z test_id=tests/discovery/test_mapping.py::test_empty_suggestion_result_is_idempotently_recorded_without_mapping_rows
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/021.xml tests/discovery/test_mapping.py::test_empty_suggestion_result_is_idempotently_recorded_without_mapping_rows
F                                                                        [100%]
=================================== FAILURES ===================================
__ test_empty_suggestion_result_is_idempotently_recorded_without_mapping_rows __

    def test_empty_suggestion_result_is_idempotently_recorded_without_mapping_rows():
        provider = FakeProvider(response=SuggestionResponse(
            provider_id="synthetic-provider", model_id="synthetic-model-v1",
            template_version="template-v1", candidates=(),
        ))
        service, _, _, repository, _ = make_service(
            provider=provider, suggestion_authorizer=FakeSuggestionAuthorizer()
        )
        kwargs = {
            "scope": scope(), "source_id": SOURCE_ID,
            "source_revision": SOURCE_REVISION, "object_id": OBJECT_ID,
            "field_id": FIELD_ID, "schema_fingerprint": FINGERPRINT,
            "request_id": REQUEST_ID,
        }
    
>       first = run(service.create_suggestion_drafts(**kwargs))

tests/discovery/test_mapping.py:1055: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
tests/discovery/test_mapping.py:47: in run
    return asyncio.run(coroutine)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

self = <dashboard_api.discovery.mapping.MappingService object at 0x7fd07824f4a0>

    async def create_suggestion_drafts(
        self,
        *,
        scope: TenantScope,
        source_id: str,
        source_revision: int,
        object_id: str,
        field_id: str,
        schema_fingerprint: str,
        request_id: str,
    ) -> tuple[MappingRevision, ...]:
        if self._suggestion_provider is None:
            raise MappingServiceError(MappingErrorCode.PROVIDER_FAILED)
        _require_request_id(request_id)
        binding = await self._resolve_binding(
            scope=scope, source_id=source_id, source_revision=source_revision,
            object_id=object_id, field_id=field_id, schema_fingerprint=schema_fingerprint,
        )
        try:
            metadata = _suggestion_metadata_from_binding(binding)
        except ValueError:
            await self._audit_suggestion_denial(
                scope=scope, binding=binding, request_id=request_id,
                reason_code="catalog_metadata_invalid",
            )
            raise MappingServiceError(MappingErrorCode.INVALID) from None
        metadata_fingerprint = _suggestion_input_fingerprint(metadata)
        try:
            envelope_size = _suggestion_envelope_size(
                metadata, destination_id=self._suggestion_destination_id,
                purpose=_SUGGESTION_PURPOSE, idempotency_key=request_id,
            )
        except (TypeError, ValueError):
            await self._audit_suggestion_denial(
                scope=scope, binding=binding, request_id=request_id,
                reason_code="metadata_envelope_invalid",
            )
            raise MappingServiceError(MappingErrorCode.INVALID) from None
        if self._suggestion_authorizer is None:
            await self._audit_suggestion_denial(
                scope=scope,
                binding=binding,
                request_id=request_id,
                reason_code="authorizer_unavailable",
            )
            raise MappingServiceError(MappingErrorCode.DENIED)
        try:
            suggestion_authorization = await self._suggestion_authorizer.is_authorized(
                scope=scope,
                source_id=source_id,
                source_revision=source_revision,
                object_id=object_id,
                field_id=field_id,
                purpose=_SUGGESTION_PURPOSE,
                destination_id=self._suggestion_destination_id,
                metadata_fingerprint=metadata_fingerprint,
            )
        except Exception:
            suggestion_authorization = None
        if (
            not isinstance(suggestion_authorization, SuggestionAuthorization)
            or suggestion_authorization.allowed is not True
            or suggestion_authorization.approved_purpose != _SUGGESTION_PURPOSE
            or suggestion_authorization.approved_destination_id != self._suggestion_destination_id
            or suggestion_authorization.approved_metadata_fingerprint != metadata_fingerprint
        ):
            await self._audit_suggestion_denial(
                scope=scope,
                binding=binding,
                request_id=request_id,
                reason_code=(
                    "metadata_export_not_approved"
                    if isinstance(suggestion_authorization, SuggestionAuthorization)
                    and suggestion_authorization.allowed is True
                    else "action_not_authorized"
                ),
            )
            raise MappingServiceError(MappingErrorCode.DENIED)
        request = SuggestionRequest(
            metadata=metadata,
            idempotency_key=request_id,
            purpose=_SUGGESTION_PURPOSE,
            destination_id=self._suggestion_destination_id,
        )
        request_fingerprint = _suggestion_request_fingerprint(
            tenant_id=scope.tenant_id,
            source_id=source_id,
            source_revision=source_revision,
            object_id=object_id,
            field_id=field_id,
            metadata=request.metadata,
            destination_id=request.destination_id,
            purpose=request.purpose,
        )
        if _suggestion_envelope_size(
            request.metadata, destination_id=request.destination_id,
            purpose=request.purpose, idempotency_key=request.idempotency_key,
        ) != envelope_size:
            raise MappingServiceError(MappingErrorCode.INVALID)
        reservation = await self._reserve_create_request(
            scope=scope,
            source_id=source_id,
            request_id=request_id,
            request_fingerprint=request_fingerprint,
        )
        if reservation.state is CreateReservationState.COMPLETED:
            revisions = reservation.receipt.revisions
            if any(
                not _matches_revision(
                    row, binding=binding, target_id=row.target_id,
                    method=MappingMethod.AI_SUGGESTED, state=MappingState.SUGGESTED,
                    created_by=scope.subject,
                )
                or not _valid_ref(row.provider_id) or not _valid_ref(row.model_id)
                or not _valid_ref(row.suggestion_id)
                or not _valid_ref(row.template_version)
                or row.input_fingerprint != metadata_fingerprint
                for row in revisions
            ):
                raise MappingServiceError(MappingErrorCode.CONFLICT)
            if (len({row.mapping_id for row in revisions}) != len(revisions)
                or len({row.target_id for row in revisions}) != len(revisions)
                or len({row.suggestion_id for row in revisions}) != len(revisions)):
                raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED)
            for row in revisions:
                await self._require_target(scope=scope, target_id=row.target_id)
            return revisions
        try:
            provider_task = asyncio.ensure_future(self._suggestion_provider.suggest(request))
        except Exception:
            await self._release_create_request(reservation)
            raise MappingServiceError(MappingErrorCode.PROVIDER_FAILED) from None
        try:
            done, _ = await asyncio.wait(
                {provider_task}, timeout=self._suggestion_timeout_seconds
            )
        except asyncio.CancelledError:
            cleanup = asyncio.create_task(
                self._stop_provider_and_reservation(provider_task, reservation)
            )
            while not cleanup.done():
                try:
                    await asyncio.shield(cleanup)
                except asyncio.CancelledError:
                    continue
            cleanup.result()
            raise
        if provider_task not in done:
            await self._stop_provider_and_reservation(provider_task, reservation)
            raise MappingServiceError(MappingErrorCode.PROVIDER_FAILED)
        try:
            response = provider_task.result()
        except asyncio.CancelledError:
            await self._release_create_request(reservation)
            raise MappingServiceError(MappingErrorCode.PROVIDER_FAILED) from None
        except Exception:
            await self._release_create_request(reservation)
            raise MappingServiceError(MappingErrorCode.PROVIDER_FAILED) from None
        if not isinstance(response, SuggestionResponse):
            await self._release_create_request(reservation)
            raise MappingServiceError(MappingErrorCode.INVALID)
        if not _valid_ref(response.provider_id) or not _valid_ref(response.model_id) or not _valid_ref(response.template_version):
            await self._release_create_request(reservation)
            raise MappingServiceError(MappingErrorCode.INVALID)
        if not isinstance(response.candidates, tuple) or len(response.candidates) > request.max_candidates:
            await self._release_create_request(reservation)
            raise MappingServiceError(MappingErrorCode.INVALID)
        if not response.candidates:
            event = MappingAuditEvent(
                tenant_id=scope.tenant_id,
                source_id=source_id,
                source_revision=source_revision,
                mapping_id=None,
                revision=None,
                target_id=None,
                actor_subject=scope.subject,
                action="mapping.suggest",
                outcome="no_candidates",
                request_id=request_id,
                schema_fingerprint=binding.schema_fingerprint,
                occurred_at=self._now(),
            )
            try:
                created = await self._create_many_with_audit(
                    revisions=(), events=(event,), reservation=reservation,
                )
            except Exception:
                await self._fence_create_request(reservation, reason_code="create_outcome_unknown")
>               raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED) from None
E               dashboard_api.discovery.mapping.MappingServiceError: MAPPING_PERSISTENCE_UNAVAILABLE

src/dashboard_api/discovery/mapping.py:714: MappingServiceError
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/021.xml -
=========================== short test summary info ============================
FAILED tests/discovery/test_mapping.py::test_empty_suggestion_result_is_idempotently_recorded_without_mapping_rows
1 failed in 0.21s
END 21/87 utc=2026-12-06T17:58:36Z exit_code=1 duration_seconds=0.511 status=FAIL cause=dashboard_api.discovery.mapping.MappingServiceError: MAPPING_PERSISTENCE_UNAVAILABLE

START 22/87 utc=2026-12-06T17:58:36Z test_id=tests/discovery/test_mapping.py::test_missing_injected_provider_disables_suggestion_without_side_effects
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/022.xml tests/discovery/test_mapping.py::test_missing_injected_provider_disables_suggestion_without_side_effects
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/022.xml -
1 passed in 0.10s
END 22/87 utc=2026-12-06T17:58:36Z exit_code=0 duration_seconds=0.408 status=PASS cause=

START 23/87 utc=2026-12-06T17:58:36Z test_id=tests/discovery/test_mapping.py::test_target_denial_and_catalog_scope_mismatch_fail_before_persistence
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/023.xml tests/discovery/test_mapping.py::test_target_denial_and_catalog_scope_mismatch_fail_before_persistence
F                                                                        [100%]
=================================== FAILURES ===================================
____ test_target_denial_and_catalog_scope_mismatch_fail_before_persistence _____

    def test_target_denial_and_catalog_scope_mismatch_fail_before_persistence():
        denied_targets = FakeTargets(allowed=set())
        service, _, _, repository, _ = make_service(targets=denied_targets)
>       with pytest.raises(MappingServiceError) as target_failure:
E       Failed: DID NOT RAISE <class 'dashboard_api.discovery.mapping.MappingServiceError'>

tests/discovery/test_mapping.py:1082: Failed
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/023.xml -
=========================== short test summary info ============================
FAILED tests/discovery/test_mapping.py::test_target_denial_and_catalog_scope_mismatch_fail_before_persistence
1 failed in 0.13s
END 23/87 utc=2026-12-06T17:58:37Z exit_code=1 duration_seconds=0.420 status=FAIL cause=Failed: DID NOT RAISE <class 'dashboard_api.discovery.mapping.MappingServiceError'>

START 24/87 utc=2026-12-06T17:58:37Z test_id=tests/discovery/test_mapping.py::test_schema_fingerprint_mismatch_and_stale_source_fail_closed
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/024.xml tests/discovery/test_mapping.py::test_schema_fingerprint_mismatch_and_stale_source_fail_closed
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/024.xml -
1 passed in 0.09s
END 24/87 utc=2026-12-06T17:58:37Z exit_code=0 duration_seconds=0.360 status=PASS cause=

START 25/87 utc=2026-12-06T17:58:37Z test_id=tests/discovery/test_mapping.py::test_approval_requires_current_exact_action_grant_and_rechecks_before_cas
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/025.xml tests/discovery/test_mapping.py::test_approval_requires_current_exact_action_grant_and_rechecks_before_cas
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/025.xml -
1 passed in 0.09s
END 25/87 utc=2026-12-06T17:58:37Z exit_code=0 duration_seconds=0.355 status=PASS cause=

START 26/87 utc=2026-12-06T17:58:37Z test_id=tests/discovery/test_mapping.py::test_missing_or_revoked_action_grant_denies_without_mapping_or_audit_mutation
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/026.xml tests/discovery/test_mapping.py::test_missing_or_revoked_action_grant_denies_without_mapping_or_audit_mutation
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/026.xml -
1 passed in 0.10s
END 26/87 utc=2026-12-06T17:58:38Z exit_code=0 duration_seconds=0.379 status=PASS cause=

START 27/87 utc=2026-12-06T17:58:38Z test_id=tests/discovery/test_mapping.py::test_decision_rejects_stale_revision_and_foreign_tenant_mapping_lookup
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/027.xml tests/discovery/test_mapping.py::test_decision_rejects_stale_revision_and_foreign_tenant_mapping_lookup
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/027.xml -
1 passed in 0.12s
END 27/87 utc=2026-12-06T17:58:38Z exit_code=0 duration_seconds=0.405 status=PASS cause=

START 28/87 utc=2026-12-06T17:58:38Z test_id=tests/discovery/test_mapping.py::test_same_decision_with_same_token_is_idempotent_and_conflicting_action_fails
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/028.xml tests/discovery/test_mapping.py::test_same_decision_with_same_token_is_idempotent_and_conflicting_action_fails
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/028.xml -
1 passed in 0.10s
END 28/87 utc=2026-12-06T17:58:38Z exit_code=0 duration_seconds=0.363 status=PASS cause=

START 29/87 utc=2026-12-06T17:58:38Z test_id=tests/discovery/test_mapping.py::test_concurrent_approve_and_reject_with_one_token_has_single_winner
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/029.xml tests/discovery/test_mapping.py::test_concurrent_approve_and_reject_with_one_token_has_single_winner
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/029.xml -
1 passed in 0.10s
END 29/87 utc=2026-12-06T17:58:39Z exit_code=0 duration_seconds=0.387 status=PASS cause=

START 30/87 utc=2026-12-06T17:58:39Z test_id=tests/discovery/test_mapping.py::test_tenant_qualified_list_and_history_never_expose_foreign_rows
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/030.xml tests/discovery/test_mapping.py::test_tenant_qualified_list_and_history_never_expose_foreign_rows
F                                                                        [100%]
=================================== FAILURES ===================================
_______ test_tenant_qualified_list_and_history_never_expose_foreign_rows _______

    def test_tenant_qualified_list_and_history_never_expose_foreign_rows():
        service, _, _, repository, _ = make_service()
        mapping_a = create_manual(service)
        catalog_b = FakeCatalog()
        catalog_b.binding = replace(catalog_b.binding, tenant_id=TENANT_B)
        service_b, _, _, _, _ = make_service(catalog=catalog_b, repository=repository)
        mapping_b = create_manual(service_b, scope=scope(TENANT_B), target_id=TARGET_B)
        child_a = run(service.revise_manual(
            scope=scope(), mapping_id=mapping_a.mapping_id, expected_revision=1,
            source_revision=SOURCE_REVISION, object_id=OBJECT_ID, field_id=FIELD_ID,
            schema_fingerprint=FINGERPRINT, target_id=TARGET_B, request_id=REQUEST_ID,
        ))
    
        listed_a = run(service.list_mappings(scope=scope()))
        history_a = run(service.history(scope=scope(), mapping_id=mapping_a.mapping_id))
        assert {row.revision.tenant_id for row in listed_a} == {TENANT_A}
        assert {row.revision.mapping_id for row in listed_a} == {mapping_a.mapping_id}
>       assert tuple(row.revision for row in history_a) == (mapping_a, child_a)
E       AssertionError: assert (1, 2) == (MappingRevis...tion_id=None))
E         
E         At index 0 diff: 1 != MappingRevision(mapping_id='40a98eff-3e88-42f0-8fcc-68e8964a3e64', tenant_id=UUID('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa'), source_id='synthetic-source-a', source_revision=7, object_id='cat2_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', field_id='fld1_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb', schema_fingerprint='fp2_cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc', target_id='synthetic.metric.balance', method=<MappingMethod.MANUAL: 'manual'>, revision=1, parent_revision=None, created_by='synthetic-actor-a', cre...
E         
E         ...Full output truncated (2 lines hidden), use '-vv' to show

tests/discovery/test_mapping.py:1244: AssertionError
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/030.xml -
=========================== short test summary info ============================
FAILED tests/discovery/test_mapping.py::test_tenant_qualified_list_and_history_never_expose_foreign_rows
1 failed in 0.13s
END 30/87 utc=2026-12-06T17:58:39Z exit_code=1 duration_seconds=0.408 status=FAIL cause=AssertionError: assert (1, 2) == (MappingRevis...tion_id=None))
  
  At index 0 diff: 1 != MappingRevision(mapping_id='40a98eff-3e88-42f0-8fcc-68e8964a3e64', tenant_id=UUID('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa'), source_id='synthetic-source-a', source_revision=7, object_id='cat2_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', field_id='fld1_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb', schema_fingerprint='fp2_cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc', target_id='synthetic.metric.balance', method=<MappingMethod.MANUAL: 'manual'>, revision=1, parent_revision=None, created_by='synthetic-actor-a', cre...
  
  ...Full output truncated (2 lines hidden), use '-vv' to show

START 31/87 utc=2026-12-06T17:58:39Z test_id=tests/discovery/test_mapping.py::test_rejection_reason_is_code_only_and_raw_text_is_rejected
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/031.xml tests/discovery/test_mapping.py::test_rejection_reason_is_code_only_and_raw_text_is_rejected
F                                                                        [100%]
=================================== FAILURES ===================================
_________ test_rejection_reason_is_code_only_and_raw_text_is_rejected __________

    def test_rejection_reason_is_code_only_and_raw_text_is_rejected():
        service, _, _, repository, _ = make_service()
        draft = create_manual(service)
        decision = decide(
            service, draft, action=MappingAction.REJECT, reason_code="semantic_mismatch"
        )
        assert decision.resulting_state is MappingState.REJECTED
        assert decision.reason_code == "semantic_mismatch"
        assert repository.events[-1].reason_code == "semantic_mismatch"
    
>       another = create_manual(service, target_id=TARGET_B)

tests/discovery/test_mapping.py:1262: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
tests/discovery/test_mapping.py:370: in create_manual
    return run(service.create_manual_draft(**values))
tests/discovery/test_mapping.py:47: in run
    return asyncio.run(coroutine)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
src/dashboard_api/discovery/mapping.py:490: in create_manual_draft
    reservation = await self._reserve_create_request(
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

self = <dashboard_api.discovery.mapping.MappingService object at 0x7f253629b7a0>

    async def _reserve_create_request(
        self, *, scope: TenantScope, source_id: str, request_id: str,
        request_fingerprint: str,
    ) -> MappingCreateReservation:
        try:
            reserve_task = asyncio.ensure_future(self._repository.reserve_create_request(
                tenant_id=scope.tenant_id,
                source_id=source_id,
                request_id=request_id,
                request_fingerprint=request_fingerprint,
                lease_seconds=_CREATE_RESERVATION_LEASE_SECONDS,
            ))
            try:
                reservation = await asyncio.shield(reserve_task)
            except asyncio.CancelledError:
                while not reserve_task.done():
                    try:
                        await asyncio.shield(reserve_task)
                    except asyncio.CancelledError:
                        continue
                    except Exception:
                        break
                if not reserve_task.cancelled():
                    try:
                        acquired = reserve_task.result()
                    except Exception:
                        acquired = None
                    if (isinstance(acquired, MappingCreateReservation)
                        and acquired.state is CreateReservationState.ACQUIRED):
                        await _await_cleanup(
                            self._repository.release_create_reservation(
                                reservation=acquired
                            )
                        )
                raise
        except Exception:
            raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED) from None
        if (not isinstance(reservation, MappingCreateReservation)
            or reservation.tenant_id != scope.tenant_id
            or reservation.source_id != source_id
            or reservation.request_id != request_id
            or reservation.request_fingerprint != request_fingerprint):
            raise MappingServiceError(MappingErrorCode.DENIED)
        if reservation.state is CreateReservationState.ACQUIRED:
            now = self._now()
            expiry = reservation.lease_expires_at
            if (not _valid_ref(reservation.reservation_token)
                or not isinstance(now, datetime)
                or now.tzinfo is None or now.utcoffset() != timedelta(0)
                or not isinstance(expiry, datetime)
                or expiry.tzinfo is None or expiry.utcoffset() != timedelta(0)
                or expiry <= now
                or expiry > now + timedelta(seconds=_CREATE_RESERVATION_LEASE_SECONDS)):
                raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED)
            return reservation
        if reservation.state is CreateReservationState.COMPLETED:
            receipt = reservation.receipt
            if (not isinstance(receipt, MappingCreateReceipt)
                or receipt.tenant_id != scope.tenant_id
                or receipt.source_id != source_id
                or receipt.request_id != request_id
                or receipt.request_fingerprint != request_fingerprint
                or not isinstance(receipt.revisions, tuple)
                or any(not isinstance(row, MappingRevision)
                       or row.tenant_id != scope.tenant_id or row.source_id != source_id
                       for row in receipt.revisions)):
                raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED)
            return reservation
        if reservation.state in (
            CreateReservationState.IN_PROGRESS,
            CreateReservationState.FENCED,
            CreateReservationState.CONFLICT,
        ):
>           raise MappingServiceError(MappingErrorCode.CONFLICT)
E           dashboard_api.discovery.mapping.MappingServiceError: MAPPING_REVISION_CONFLICT

src/dashboard_api/discovery/mapping.py:1245: MappingServiceError
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/031.xml -
=========================== short test summary info ============================
FAILED tests/discovery/test_mapping.py::test_rejection_reason_is_code_only_and_raw_text_is_rejected
1 failed in 0.23s
END 31/87 utc=2026-12-06T17:58:40Z exit_code=1 duration_seconds=0.523 status=FAIL cause=dashboard_api.discovery.mapping.MappingServiceError: MAPPING_REVISION_CONFLICT

START 32/87 utc=2026-12-06T17:58:40Z test_id=tests/discovery/test_mapping.py::test_child_revision_is_immutable_and_does_not_inherit_approval
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/032.xml tests/discovery/test_mapping.py::test_child_revision_is_immutable_and_does_not_inherit_approval
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/032.xml -
1 passed in 0.10s
END 32/87 utc=2026-12-06T17:58:40Z exit_code=0 duration_seconds=0.402 status=PASS cause=

START 33/87 utc=2026-12-06T17:58:40Z test_id=tests/discovery/test_mapping.py::test_repository_conflict_or_storage_failure_cannot_partially_decide
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/033.xml tests/discovery/test_mapping.py::test_repository_conflict_or_storage_failure_cannot_partially_decide
F                                                                        [100%]
=================================== FAILURES ===================================
_____ test_repository_conflict_or_storage_failure_cannot_partially_decide ______

    def test_repository_conflict_or_storage_failure_cannot_partially_decide():
        authorizer = FakeDecisionAuthorizer(allowed=True)
        service, _, _, repository, _ = make_service(authorizer=authorizer)
        draft = create_manual(service)
        repository.force_conflict = True
        before_events = tuple(repository.events)
    
        with pytest.raises(MappingServiceError) as failure:
            decide(service, draft, action=MappingAction.APPROVE)
        assert failure.value.code is MappingErrorCode.CONFLICT
        assert tuple(repository.events) == before_events
        assert not repository.decisions
        assert run(service.get(scope=scope(), mapping_id=draft.mapping_id)).state is MappingState.DRAFT
    
        repository.force_conflict = False
        repository.fail_mutation = True
        with pytest.raises(MappingServiceError) as create_failure:
            create_manual(service, target_id="synthetic.metric.new")
>       assert create_failure.value.code is MappingErrorCode.CONFLICT
E       AssertionError: assert <MappingErrorCode.TARGET_INVALID: 'MAPPING_TARGET_INVALID'> is <MappingErrorCode.CONFLICT: 'MAPPING_REVISION_CONFLICT'>
E        +  where <MappingErrorCode.TARGET_INVALID: 'MAPPING_TARGET_INVALID'> = MappingServiceError('MAPPING_TARGET_INVALID').code
E        +    where MappingServiceError('MAPPING_TARGET_INVALID') = <ExceptionInfo MappingServiceError('MAPPING_TARGET_INVALID') tblen=8>.value
E        +  and   <MappingErrorCode.CONFLICT: 'MAPPING_REVISION_CONFLICT'> = MappingErrorCode.CONFLICT

tests/discovery/test_mapping.py:1310: AssertionError
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/033.xml -
=========================== short test summary info ============================
FAILED tests/discovery/test_mapping.py::test_repository_conflict_or_storage_failure_cannot_partially_decide
1 failed in 0.13s
END 33/87 utc=2026-12-06T17:58:41Z exit_code=1 duration_seconds=0.403 status=FAIL cause=AssertionError: assert <MappingErrorCode.TARGET_INVALID: 'MAPPING_TARGET_INVALID'> is <MappingErrorCode.CONFLICT: 'MAPPING_REVISION_CONFLICT'>
 +  where <MappingErrorCode.TARGET_INVALID: 'MAPPING_TARGET_INVALID'> = MappingServiceError('MAPPING_TARGET_INVALID').code
 +    where MappingServiceError('MAPPING_TARGET_INVALID') = <ExceptionInfo MappingServiceError('MAPPING_TARGET_INVALID') tblen=8>.value
 +  and   <MappingErrorCode.CONFLICT: 'MAPPING_REVISION_CONFLICT'> = MappingErrorCode.CONFLICT

START 34/87 utc=2026-12-06T17:58:41Z test_id=tests/discovery/test_mapping.py::test_invalid_provider_candidates_fail_as_a_batch_without_partial_records
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/034.xml tests/discovery/test_mapping.py::test_invalid_provider_candidates_fail_as_a_batch_without_partial_records
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/034.xml -
1 passed in 0.11s
END 34/87 utc=2026-12-06T17:58:41Z exit_code=0 duration_seconds=0.401 status=PASS cause=

START 35/87 utc=2026-12-06T17:58:41Z test_id=tests/discovery/test_mapping.py::test_duplicate_suggestion_ids_are_rejected_as_a_batch
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/035.xml tests/discovery/test_mapping.py::test_duplicate_suggestion_ids_are_rejected_as_a_batch
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/035.xml -
1 passed in 0.10s
END 35/87 utc=2026-12-06T17:58:41Z exit_code=0 duration_seconds=0.382 status=PASS cause=

START 36/87 utc=2026-12-06T17:58:41Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[manual-authorized-approval]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/036.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[manual-authorized-approval]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/036.xml -
1 passed in 0.02s
END 36/87 utc=2026-12-06T17:58:42Z exit_code=0 duration_seconds=0.281 status=PASS cause=

START 37/87 utc=2026-12-06T17:58:42Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[suggestion-is-untrusted]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/037.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[suggestion-is-untrusted]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/037.xml -
1 passed in 0.02s
END 37/87 utc=2026-12-06T17:58:42Z exit_code=0 duration_seconds=0.281 status=PASS cause=

START 38/87 utc=2026-12-06T17:58:42Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[explicit-suggestion-approval]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/038.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[explicit-suggestion-approval]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/038.xml -
1 passed in 0.02s
END 38/87 utc=2026-12-06T17:58:42Z exit_code=0 duration_seconds=0.298 status=PASS cause=

START 39/87 utc=2026-12-06T17:58:42Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[edit-creates-child-revision]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/039.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[edit-creates-child-revision]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/039.xml -
1 passed in 0.01s
END 39/87 utc=2026-12-06T17:58:43Z exit_code=0 duration_seconds=0.287 status=PASS cause=

START 40/87 utc=2026-12-06T17:58:43Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[cross-tenant-denied-before-effects]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/040.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[cross-tenant-denied-before-effects]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/040.xml -
1 passed in 0.02s
END 40/87 utc=2026-12-06T17:58:43Z exit_code=0 duration_seconds=0.286 status=PASS cause=

START 41/87 utc=2026-12-06T17:58:43Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[role-cannot-decide]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/041.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[role-cannot-decide]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/041.xml -
1 passed in 0.02s
END 41/87 utc=2026-12-06T17:58:43Z exit_code=0 duration_seconds=0.283 status=PASS cause=

START 42/87 utc=2026-12-06T17:58:43Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[role-labels-do-not-grant-actions]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/042.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[role-labels-do-not-grant-actions]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/042.xml -
1 passed in 0.02s
END 42/87 utc=2026-12-06T17:58:43Z exit_code=0 duration_seconds=0.297 status=PASS cause=

START 43/87 utc=2026-12-06T17:58:43Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[role-revoked-before-commit]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/043.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[role-revoked-before-commit]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/043.xml -
1 passed in 0.01s
END 43/87 utc=2026-12-06T17:58:44Z exit_code=0 duration_seconds=0.285 status=PASS cause=

START 44/87 utc=2026-12-06T17:58:44Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[decision-grant-bound-to-resource-tuple]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/044.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[decision-grant-bound-to-resource-tuple]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/044.xml -
1 passed in 0.02s
END 44/87 utc=2026-12-06T17:58:44Z exit_code=0 duration_seconds=0.282 status=PASS cause=

START 45/87 utc=2026-12-06T17:58:44Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[target-missing-or-unauthorized]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/045.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[target-missing-or-unauthorized]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/045.xml -
1 passed in 0.02s
END 45/87 utc=2026-12-06T17:58:44Z exit_code=0 duration_seconds=0.295 status=PASS cause=

START 46/87 utc=2026-12-06T17:58:44Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[list-and-get-do-not-enumerate-foreign-mappings]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/046.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[list-and-get-do-not-enumerate-foreign-mappings]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/046.xml -
1 passed in 0.01s
END 46/87 utc=2026-12-06T17:58:45Z exit_code=0 duration_seconds=0.283 status=PASS cause=

START 47/87 utc=2026-12-06T17:58:45Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[approval-does-not-inherit-or-bulk-approve]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/047.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[approval-does-not-inherit-or-bulk-approve]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/047.xml -
1 passed in 0.01s
END 47/87 utc=2026-12-06T17:58:45Z exit_code=0 duration_seconds=0.274 status=PASS cause=

START 48/87 utc=2026-12-06T17:58:45Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[replay-after-newer-revision]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/048.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[replay-after-newer-revision]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/048.xml -
1 passed in 0.02s
END 48/87 utc=2026-12-06T17:58:45Z exit_code=0 duration_seconds=0.293 status=PASS cause=

START 49/87 utc=2026-12-06T17:58:45Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[no-rows-or-secrets-to-provider]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/049.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[no-rows-or-secrets-to-provider]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/049.xml -
1 passed in 0.02s
END 49/87 utc=2026-12-06T17:58:45Z exit_code=0 duration_seconds=0.286 status=PASS cause=

START 50/87 utc=2026-12-06T17:58:45Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[malformed-or-foreign-candidate]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/050.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[malformed-or-foreign-candidate]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/050.xml -
1 passed in 0.01s
END 50/87 utc=2026-12-06T17:58:46Z exit_code=0 duration_seconds=0.289 status=PASS cause=

START 51/87 utc=2026-12-06T17:58:46Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[stale-schema-or-source-revision]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/051.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[stale-schema-or-source-revision]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/051.xml -
1 passed in 0.02s
END 51/87 utc=2026-12-06T17:58:46Z exit_code=0 duration_seconds=0.287 status=PASS cause=

START 52/87 utc=2026-12-06T17:58:46Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[compare-and-swap-race]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/052.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[compare-and-swap-race]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/052.xml -
1 passed in 0.01s
END 52/87 utc=2026-12-06T17:58:46Z exit_code=0 duration_seconds=0.305 status=PASS cause=

START 53/87 utc=2026-12-06T17:58:46Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[idempotent-retry-and-conflict]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/053.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[idempotent-retry-and-conflict]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/053.xml -
1 passed in 0.02s
END 53/87 utc=2026-12-06T17:58:47Z exit_code=0 duration_seconds=0.294 status=PASS cause=

START 54/87 utc=2026-12-06T17:58:47Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[transaction-failure-is-atomic]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/054.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[transaction-failure-is-atomic]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/054.xml -
1 passed in 0.02s
END 54/87 utc=2026-12-06T17:58:47Z exit_code=0 duration_seconds=0.287 status=PASS cause=

START 55/87 utc=2026-12-06T17:58:47Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[audit-and-reason-redaction]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/055.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[audit-and-reason-redaction]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/055.xml -
1 passed in 0.02s
END 55/87 utc=2026-12-06T17:58:47Z exit_code=0 duration_seconds=0.273 status=PASS cause=

START 56/87 utc=2026-12-06T17:58:47Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[metadata-size-boundary]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/056.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[metadata-size-boundary]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/056.xml -
1 passed in 0.02s
END 56/87 utc=2026-12-06T17:58:47Z exit_code=0 duration_seconds=0.294 status=PASS cause=

START 57/87 utc=2026-12-06T17:58:47Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[ambiguous-empty-unsupported-candidate]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/057.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[ambiguous-empty-unsupported-candidate]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/057.xml -
1 passed in 0.02s
END 57/87 utc=2026-12-06T17:58:48Z exit_code=0 duration_seconds=0.280 status=PASS cause=

START 58/87 utc=2026-12-06T17:58:48Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[unicode-and-instruction-shaped-label]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/058.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[unicode-and-instruction-shaped-label]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/058.xml -
1 passed in 0.01s
END 58/87 utc=2026-12-06T17:58:48Z exit_code=0 duration_seconds=0.276 status=PASS cause=

START 59/87 utc=2026-12-06T17:58:48Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[provider-timeout-or-invalid-response]
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/059.xml 'tests/discovery/test_mapping_contract.py::test_mapping_v1_case_vectors_are_complete[provider-timeout-or-invalid-response]'
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/059.xml -
1 passed in 0.01s
END 59/87 utc=2026-12-06T17:58:48Z exit_code=0 duration_seconds=0.276 status=PASS cause=

START 60/87 utc=2026-12-06T17:58:48Z test_id=tests/discovery/test_mapping_contract.py::test_mapping_v1_case_ids_are_unique_and_synthetic
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/060.xml tests/discovery/test_mapping_contract.py::test_mapping_v1_case_ids_are_unique_and_synthetic
F                                                                        [100%]
=================================== FAILURES ===================================
______________ test_mapping_v1_case_ids_are_unique_and_synthetic _______________

    def test_mapping_v1_case_ids_are_unique_and_synthetic() -> None:
        """Keep test vectors identifiable and free of customer-specific values."""
        ids = [case.case_id for case in CASES]
        assert len(ids) == len(set(ids))
        allowed_synthetic_tenants = {"tenant-a", "tenant-b"}
        for case in CASES:
            context = " ".join(
                (case.setup, case.action, case.expected, case.security_boundary)
            )
            mentioned_tenants = set(re.findall(r"\btenant-[a-z]+\b", context))
>           assert mentioned_tenants <= allowed_synthetic_tenants
E           AssertionError: assert {'tenant-b', 'tenant-scoped'} <= {'tenant-a', 'tenant-b'}
E             
E             Extra items in the left set:
E             'tenant-scoped'

tests/discovery/test_mapping_contract.py:217: AssertionError
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/060.xml -
=========================== short test summary info ============================
FAILED tests/discovery/test_mapping_contract.py::test_mapping_v1_case_ids_are_unique_and_synthetic
1 failed in 0.03s
END 60/87 utc=2026-12-06T17:58:49Z exit_code=1 duration_seconds=0.313 status=FAIL cause=AssertionError: assert {'tenant-b', 'tenant-scoped'} <= {'tenant-a', 'tenant-b'}
  
  Extra items in the left set:
  'tenant-scoped'

START 61/87 utc=2026-12-06T17:58:49Z test_id=tests/discovery/test_reconciliation.py::test_matching_approved_binding_remains_effective
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/061.xml tests/discovery/test_reconciliation.py::test_matching_approved_binding_remains_effective
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/061.xml -
1 passed in 0.12s
END 61/87 utc=2026-12-06T17:58:49Z exit_code=0 duration_seconds=0.401 status=PASS cause=

START 62/87 utc=2026-12-06T17:58:49Z test_id=tests/discovery/test_reconciliation.py::test_missing_and_changed_field_are_non_effective
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/062.xml tests/discovery/test_reconciliation.py::test_missing_and_changed_field_are_non_effective
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/062.xml -
1 passed in 0.11s
END 62/87 utc=2026-12-06T17:58:49Z exit_code=0 duration_seconds=0.392 status=PASS cause=

START 63/87 utc=2026-12-06T17:58:49Z test_id=tests/discovery/test_reconciliation.py::test_partial_catalog_pages_do_not_prove_a_bound_object_missing
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/063.xml tests/discovery/test_reconciliation.py::test_partial_catalog_pages_do_not_prove_a_bound_object_missing
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/063.xml -
1 passed in 0.10s
END 63/87 utc=2026-12-06T17:58:50Z exit_code=0 duration_seconds=0.380 status=PASS cause=

START 64/87 utc=2026-12-06T17:58:50Z test_id=tests/discovery/test_reconciliation.py::test_absence_is_bound_to_exact_object_and_cannot_invalidate_another_mapping
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/064.xml tests/discovery/test_reconciliation.py::test_absence_is_bound_to_exact_object_and_cannot_invalidate_another_mapping
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/064.xml -
1 passed in 0.11s
END 64/87 utc=2026-12-06T17:58:50Z exit_code=0 duration_seconds=0.390 status=PASS cause=

START 65/87 utc=2026-12-06T17:58:50Z test_id=tests/discovery/test_reconciliation.py::test_ambiguous_and_single_replacement_are_never_selected
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/065.xml tests/discovery/test_reconciliation.py::test_ambiguous_and_single_replacement_are_never_selected
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/065.xml -
1 passed in 0.10s
END 65/87 utc=2026-12-06T17:58:51Z exit_code=0 duration_seconds=0.384 status=PASS cause=

START 66/87 utc=2026-12-06T17:58:51Z test_id=tests/discovery/test_reconciliation.py::test_unavailable_preserves_effectiveness_and_is_not_missing
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/066.xml tests/discovery/test_reconciliation.py::test_unavailable_preserves_effectiveness_and_is_not_missing
F                                                                        [100%]
=================================== FAILURES ===================================
_________ test_unavailable_preserves_effectiveness_and_is_not_missing __________

    def test_unavailable_preserves_effectiveness_and_is_not_missing():
        binding, *_ = make_binding()
        unavailable = reconcile_mapping(binding, None, scope=SCOPE)
        assert unavailable.state is ReconciliationState.UNAVAILABLE
        assert unavailable.effective is True
        assert reconcile_mapping(binding, page(binding, state=DiscoveryState.UNAVAILABLE), scope=SCOPE).state is ReconciliationState.UNAVAILABLE
        assert reconcile_mapping(binding, unsupported_page(binding), scope=SCOPE).state is ReconciliationState.UNSUPPORTED
>       assert reconcile_mapping(binding, page(binding, revision=5), scope=SCOPE).state is ReconciliationState.SOURCE_REVISION_CHANGED

tests/discovery/test_reconciliation.py:164: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
src/dashboard_api/discovery/reconciliation.py:97: in reconcile_mapping
    _validate_observation(observation)
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

observation = CatalogPage(tenant_id=UUID('00000000-0000-0000-0000-000000000001'), source_id='synthetic-source', source_revision=5, items=(), next_page_token=None, state=<DiscoveryState.PRESENT: 'present'>, exact_object_ids=())

    def _validate_observation(observation: CatalogPage) -> None:
        if (not isinstance(observation, CatalogPage) or not isinstance(observation.tenant_id, UUID)
                or not isinstance(observation.source_id, str)
                or re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", observation.source_id) is None
                or type(observation.source_revision) is not int or observation.source_revision < 1
                or not isinstance(observation.state, DiscoveryState)
                or not isinstance(observation.items, tuple)
                or not isinstance(observation.exact_object_ids, tuple)
                or any(not isinstance(handle, str) or re.fullmatch(r"cat2_[a-f0-9]{64}", handle) is None
                       for handle in observation.exact_object_ids)
                or len(set(observation.exact_object_ids)) != len(observation.exact_object_ids)
                or (observation.next_page_token is not None and
                    (not isinstance(observation.next_page_token, str) or len(observation.next_page_token) > 2048))):
            raise ValueError("invalid catalog observation")
        objects = set()
        for item in observation.items:
            if (not isinstance(item, CatalogObject)
                    or not isinstance(item.object_id, str) or re.fullmatch(r"cat2_[a-f0-9]{64}", item.object_id) is None
                    or not isinstance(item.fingerprint, str)
                    or re.fullmatch(r"fp2_[a-f0-9]{64}", item.fingerprint) is None
                    or not isinstance(item.fields, tuple)):
                raise ValueError("invalid catalog observation")
            if item.object_id in objects:
                raise ValueError("invalid catalog observation")
            objects.add(item.object_id)
            if any(not isinstance(field, CatalogField) for field in item.fields):
                raise ValueError("invalid catalog observation")
            field_ids = [field.field_id for field in item.fields]
            if (any(not isinstance(field_id, str) or re.fullmatch(r"fld1_[a-f0-9]{64}", field_id) is None
                    for field_id in field_ids) or len(field_ids) != len(set(field_ids))):
                raise ValueError("invalid catalog observation")
        has_items = bool(observation.items)
        has_next = observation.next_page_token is not None
        if observation.state is DiscoveryState.PRESENT and not (has_items or has_next):
>           raise ValueError("invalid catalog observation state")
E           ValueError: invalid catalog observation state

src/dashboard_api/discovery/reconciliation.py:234: ValueError
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/066.xml -
=========================== short test summary info ============================
FAILED tests/discovery/test_reconciliation.py::test_unavailable_preserves_effectiveness_and_is_not_missing
1 failed in 0.13s
END 66/87 utc=2026-12-06T17:58:51Z exit_code=1 duration_seconds=0.415 status=FAIL cause=ValueError: invalid catalog observation state

START 67/87 utc=2026-12-06T17:58:51Z test_id=tests/discovery/test_reconciliation.py::test_scope_mismatch_fails_closed_and_staleness_does_not_clear_on_reappearance
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/067.xml tests/discovery/test_reconciliation.py::test_scope_mismatch_fails_closed_and_staleness_does_not_clear_on_reappearance
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/067.xml -
1 passed in 0.10s
END 67/87 utc=2026-12-06T17:58:51Z exit_code=0 duration_seconds=0.360 status=PASS cause=

START 68/87 utc=2026-12-06T17:58:51Z test_id=tests/discovery/test_reconciliation.py::test_candidate_ids_must_be_exact_and_belong_to_bound_object
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/068.xml tests/discovery/test_reconciliation.py::test_candidate_ids_must_be_exact_and_belong_to_bound_object
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/068.xml -
1 passed in 0.11s
END 68/87 utc=2026-12-06T17:58:52Z exit_code=0 duration_seconds=0.404 status=PASS cause=

START 69/87 utc=2026-12-06T17:58:52Z test_id=tests/discovery/test_reconciliation.py::test_current_unapproved_binding_is_not_effective_and_field_states_stay_distinct
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/069.xml tests/discovery/test_reconciliation.py::test_current_unapproved_binding_is_not_effective_and_field_states_stay_distinct
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/069.xml -
1 passed in 0.10s
END 69/87 utc=2026-12-06T17:58:52Z exit_code=0 duration_seconds=0.383 status=PASS cause=

START 70/87 utc=2026-12-06T17:58:52Z test_id=tests/discovery/test_reconciliation.py::test_malformed_page_state_combination_is_rejected
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/070.xml tests/discovery/test_reconciliation.py::test_malformed_page_state_combination_is_rejected
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/070.xml -
1 passed in 0.11s
END 70/87 utc=2026-12-06T17:58:52Z exit_code=0 duration_seconds=0.388 status=PASS cause=

START 71/87 utc=2026-12-06T17:58:52Z test_id=tests/discovery/test_reconciliation_contract.py::test_reconciliation_vectors_are_complete_design_cases
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/071.xml tests/discovery/test_reconciliation_contract.py::test_reconciliation_vectors_are_complete_design_cases
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/071.xml -
1 passed in 0.01s
END 71/87 utc=2026-12-06T17:58:53Z exit_code=0 duration_seconds=0.281 status=PASS cause=

START 72/87 utc=2026-12-06T17:58:53Z test_id=tests/discovery/test_reconciliation_contract.py::test_reconciliation_vector_ids_and_tenant_names_are_synthetic
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/072.xml tests/discovery/test_reconciliation_contract.py::test_reconciliation_vector_ids_and_tenant_names_are_synthetic
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/072.xml -
1 passed in 0.01s
END 72/87 utc=2026-12-06T17:58:53Z exit_code=0 duration_seconds=0.282 status=PASS cause=

START 73/87 utc=2026-12-06T17:58:53Z test_id=tests/discovery/test_synthetic_workflow.py::test_discovery_suggestion_approval_reconciliation_and_lineage_provenance
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/073.xml tests/discovery/test_synthetic_workflow.py::test_discovery_suggestion_approval_reconciliation_and_lineage_provenance
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/073.xml -
1 passed in 0.12s
END 73/87 utc=2026-12-06T17:58:53Z exit_code=0 duration_seconds=0.409 status=PASS cause=

START 74/87 utc=2026-12-06T17:58:53Z test_id=tests/discovery/test_synthetic_workflow.py::test_cross_tenant_suggestion_attempt_does_not_dispatch_or_create_success
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/074.xml tests/discovery/test_synthetic_workflow.py::test_cross_tenant_suggestion_attempt_does_not_dispatch_or_create_success
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/074.xml -
1 passed in 0.12s
END 74/87 utc=2026-12-06T17:58:54Z exit_code=0 duration_seconds=0.404 status=PASS cause=

START 75/87 utc=2026-12-06T17:58:54Z test_id=tests/discovery/test_synthetic_workflow.py::test_unavailable_absent_null_and_numeric_zero_keep_distinct_states
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/075.xml tests/discovery/test_synthetic_workflow.py::test_unavailable_absent_null_and_numeric_zero_keep_distinct_states
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/075.xml -
1 passed in 0.12s
END 75/87 utc=2026-12-06T17:58:54Z exit_code=0 duration_seconds=0.401 status=PASS cause=

START 76/87 utc=2026-12-06T17:58:54Z test_id=tests/discovery/test_workflow_contract.py::test_workflow_vectors_are_complete_design_cases
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/076.xml tests/discovery/test_workflow_contract.py::test_workflow_vectors_are_complete_design_cases
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/076.xml -
1 passed in 0.02s
END 76/87 utc=2026-12-06T17:58:55Z exit_code=0 duration_seconds=0.284 status=PASS cause=

START 77/87 utc=2026-12-06T17:58:55Z test_id=tests/discovery/test_workflow_contract.py::test_workflow_vector_ids_and_tenant_names_are_synthetic
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/077.xml tests/discovery/test_workflow_contract.py::test_workflow_vector_ids_and_tenant_names_are_synthetic
.                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/077.xml -
1 passed in 0.02s
END 77/87 utc=2026-12-06T17:58:55Z exit_code=0 duration_seconds=0.280 status=PASS cause=

START 78/87 utc=2026-12-06T17:58:55Z test_id=tests/test_metadata_migrations.py::test_migration_from_empty_database_creates_versioned_tenant_schema
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/078.xml tests/test_metadata_migrations.py::test_migration_from_empty_database_creates_versioned_tenant_schema
s                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/078.xml -
=========================== short test summary info ============================
SKIPPED [1] tests/test_metadata_migrations.py:176: provide isolated PostgreSQL migration and app URLs
1 skipped in 0.52s
END 78/87 utc=2026-12-06T17:58:56Z exit_code=0 duration_seconds=0.870 status=SKIPPED cause=provide isolated PostgreSQL migration and app URLs

START 79/87 utc=2026-12-06T17:58:56Z test_id=tests/test_metadata_migrations.py::test_dashboard_metadata_tables_have_forced_rls_and_append_only_app_grants
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/079.xml tests/test_metadata_migrations.py::test_dashboard_metadata_tables_have_forced_rls_and_append_only_app_grants
s                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/079.xml -
=========================== short test summary info ============================
SKIPPED [1] tests/test_metadata_migrations.py:224: provide isolated PostgreSQL migration and app URLs
1 skipped in 0.33s
END 79/87 utc=2026-12-06T17:58:56Z exit_code=0 duration_seconds=0.666 status=SKIPPED cause=provide isolated PostgreSQL migration and app URLs

START 80/87 utc=2026-12-06T17:58:56Z test_id=tests/test_metadata_migrations.py::test_downgrade_removes_only_the_owned_metadata_schema
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/080.xml tests/test_metadata_migrations.py::test_downgrade_removes_only_the_owned_metadata_schema
s                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/080.xml -
=========================== short test summary info ============================
SKIPPED [1] tests/test_metadata_migrations.py:269: provide isolated PostgreSQL migration and app URLs
1 skipped in 0.43s
END 80/87 utc=2026-12-06T17:58:57Z exit_code=0 duration_seconds=0.822 status=SKIPPED cause=provide isolated PostgreSQL migration and app URLs

START 81/87 utc=2026-12-06T17:58:57Z test_id=tests/test_metadata_migrations.py::test_runtime_login_cannot_run_migrations
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/081.xml tests/test_metadata_migrations.py::test_runtime_login_cannot_run_migrations
s                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/081.xml -
=========================== short test summary info ============================
SKIPPED [1] tests/test_metadata_migrations.py:288: provide isolated PostgreSQL migration and app URLs
1 skipped in 0.34s
END 81/87 utc=2026-12-06T17:58:58Z exit_code=0 duration_seconds=0.665 status=SKIPPED cause=provide isolated PostgreSQL migration and app URLs

START 82/87 utc=2026-12-06T17:58:58Z test_id=tests/test_metadata_migrations.py::test_runtime_role_sees_only_current_tenant_and_fails_closed_without_context
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/082.xml tests/test_metadata_migrations.py::test_runtime_role_sees_only_current_tenant_and_fails_closed_without_context
s                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/082.xml -
=========================== short test summary info ============================
SKIPPED [1] tests/test_metadata_migrations.py:299: provide isolated PostgreSQL migration and app URLs
1 skipped in 0.37s
END 82/87 utc=2026-12-06T17:58:59Z exit_code=0 duration_seconds=0.702 status=SKIPPED cause=provide isolated PostgreSQL migration and app URLs

START 83/87 utc=2026-12-06T17:58:59Z test_id=tests/test_metadata_migrations.py::test_runtime_role_cannot_write_across_tenants
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/083.xml tests/test_metadata_migrations.py::test_runtime_role_cannot_write_across_tenants
s                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/083.xml -
=========================== short test summary info ============================
SKIPPED [1] tests/test_metadata_migrations.py:332: provide isolated PostgreSQL migration and app URLs
1 skipped in 0.34s
END 83/87 utc=2026-12-06T17:58:59Z exit_code=0 duration_seconds=0.695 status=SKIPPED cause=provide isolated PostgreSQL migration and app URLs

START 84/87 utc=2026-12-06T17:58:59Z test_id=tests/test_metadata_migrations.py::test_runtime_role_cannot_manage_schema_or_mutate_audit_history
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/084.xml tests/test_metadata_migrations.py::test_runtime_role_cannot_manage_schema_or_mutate_audit_history
s                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/084.xml -
=========================== short test summary info ============================
SKIPPED [1] tests/test_metadata_migrations.py:370: provide isolated PostgreSQL migration and app URLs
1 skipped in 0.34s
END 84/87 utc=2026-12-06T17:59:00Z exit_code=0 duration_seconds=0.671 status=SKIPPED cause=provide isolated PostgreSQL migration and app URLs

START 85/87 utc=2026-12-06T17:59:00Z test_id=tests/test_metadata_migrations.py::test_dashboard_adapter_round_trips_layout_history_in_tenant_metadata
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/085.xml tests/test_metadata_migrations.py::test_dashboard_adapter_round_trips_layout_history_in_tenant_metadata
s                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/085.xml -
=========================== short test summary info ============================
SKIPPED [1] tests/test_metadata_migrations.py:422: provide isolated PostgreSQL migration and app URLs
1 skipped in 0.36s
END 85/87 utc=2026-12-06T17:59:01Z exit_code=0 duration_seconds=0.690 status=SKIPPED cause=provide isolated PostgreSQL migration and app URLs

START 86/87 utc=2026-12-06T17:59:01Z test_id=tests/test_metadata_migrations.py::test_dashboard_adapter_compare_and_swap_allows_exactly_one_concurrent_edit
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/086.xml tests/test_metadata_migrations.py::test_dashboard_adapter_compare_and_swap_allows_exactly_one_concurrent_edit
s                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/086.xml -
=========================== short test summary info ============================
SKIPPED [1] tests/test_metadata_migrations.py:479: provide isolated PostgreSQL migration and app URLs
1 skipped in 0.32s
END 86/87 utc=2026-12-06T17:59:01Z exit_code=0 duration_seconds=0.645 status=SKIPPED cause=provide isolated PostgreSQL migration and app URLs

START 87/87 utc=2026-12-06T17:59:01Z test_id=tests/test_metadata_migrations.py::test_dashboard_adapter_enforces_rls_and_hides_another_tenant_dashboard
COMMAND /usr/bin/timeout 30s env -u DATABASE_URL -u DASHBOARD_DATABASE_URL -u DASHBOARD_TEST_MIGRATION_DATABASE_URL -u DASHBOARD_TEST_APP_DATABASE_URL PYTHONPATH=src /tmp/w08-worker1-venv/bin/python -m pytest -q -ra --junitxml=/workspace/work/w08-evidence/worker1-remaining-junit/087.xml tests/test_metadata_migrations.py::test_dashboard_adapter_enforces_rls_and_hides_another_tenant_dashboard
s                                                                        [100%]
- generated xml file: /workspace/work/w08-evidence/worker1-remaining-junit/087.xml -
=========================== short test summary info ============================
SKIPPED [1] tests/test_metadata_migrations.py:553: provide isolated PostgreSQL migration and app URLs
1 skipped in 0.36s
END 87/87 utc=2026-12-06T17:59:02Z exit_code=0 duration_seconds=0.704 status=SKIPPED cause=provide isolated PostgreSQL migration and app URLs
overall_end_utc=2026-12-06T17:59:02Z overall_duration_seconds=34.675
~~~~

## `worker2.log`

~~~~text
W08 Worker 2 evidence
revision=a105264fa7ecf78b91924e8a1b5f737e63eba58b
git_status=## HEAD (no branch)
python=Python 3.12.14
uv=uv 0.13.9 (x86_64-unknown-linux-gnu)
pytest=pytest 8.3.5
python_dependencies=fastapi 0.115.12 starlette 0.46.2 pydantic 2.14.4 httpx 0.28.1
start_utc=2026-12-06T17:44:28Z
command=PYTHONPATH=src UV_CACHE_DIR=/tmp/uv-cache-w08-worker2 uv run --locked --extra dev python -m pytest -q tests/analytics tests/dashboard --ignore-glob=tests/dashboard/*_integration_specification.py tests/test_semantic_api.py tests/test_semantic_json_contract.py tests/test_tenant_authorization.py tests/test_tenant_authorization_integration.py --junitxml=/workspace/work/w08-evidence/worker2.xml

==================================== ERRORS ====================================
________ ERROR collecting tests/analytics/test_semantic_api_identity.py ________
tests/analytics/test_semantic_api_identity.py:153: in <module>
    "provider_value", [model("model.other"), model().model_copy(update={"revision": True}), object()]
E   TypeError: model() takes 0 positional arguments but 1 was given
_____ ERROR collecting tests/dashboard/test_dashboard_api_specification.py _____
ImportError while importing test module '/tmp/dashboard-w08-worker2/tests/dashboard/test_dashboard_api_specification.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
tests/dashboard/test_dashboard_api_specification.py:12: in <module>
    from dashboard_api.main import create_app
src/dashboard_api/main.py:10: in <module>
    from starlette.types import RequestResponseEndpoint
E   ImportError: cannot import name 'RequestResponseEndpoint' from 'starlette.types' (/tmp/dashboard-w08-worker2/.venv/lib/python3.12/site-packages/starlette/types.py)
__ ERROR collecting tests/dashboard/test_dashboard_json_http_specification.py __
ImportError while importing test module '/tmp/dashboard-w08-worker2/tests/dashboard/test_dashboard_json_http_specification.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
tests/dashboard/test_dashboard_json_http_specification.py:26: in <module>
    from dashboard_api.main import create_app
src/dashboard_api/main.py:10: in <module>
    from starlette.types import RequestResponseEndpoint
E   ImportError: cannot import name 'RequestResponseEndpoint' from 'starlette.types' (/tmp/dashboard-w08-worker2/.venv/lib/python3.12/site-packages/starlette/types.py)
____________ ERROR collecting tests/dashboard/test_visualization.py ____________
tests/dashboard/test_visualization.py:244: in <module>
    SemanticValueState.STALE,
E   AttributeError: type object 'SemanticValueState' has no attribute 'STALE'
_________________ ERROR collecting tests/test_semantic_api.py __________________
ImportError while importing test module '/tmp/dashboard-w08-worker2/tests/test_semantic_api.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
tests/test_semantic_api.py:37: in <module>
    from dashboard_api.main import create_app
src/dashboard_api/main.py:10: in <module>
    from starlette.types import RequestResponseEndpoint
E   ImportError: cannot import name 'RequestResponseEndpoint' from 'starlette.types' (/tmp/dashboard-w08-worker2/.venv/lib/python3.12/site-packages/starlette/types.py)
____________ ERROR collecting tests/test_semantic_json_contract.py _____________
ImportError while importing test module '/tmp/dashboard-w08-worker2/tests/test_semantic_json_contract.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
tests/test_semantic_json_contract.py:15: in <module>
    from dashboard_api.main import create_app
src/dashboard_api/main.py:10: in <module>
    from starlette.types import RequestResponseEndpoint
E   ImportError: cannot import name 'RequestResponseEndpoint' from 'starlette.types' (/tmp/dashboard-w08-worker2/.venv/lib/python3.12/site-packages/starlette/types.py)
=============================== warnings summary ===============================
.venv/lib/python3.12/site-packages/starlette/testclient.py:37
  /tmp/dashboard-w08-worker2/.venv/lib/python3.12/site-packages/starlette/testclient.py:37: DeprecationWarning: The anyio.abc.BlockingPortal alias is deprecated, use anyio.from_thread.BlockingPortal instead.
    _PortalFactoryType = typing.Callable[[], typing.ContextManager[anyio.abc.BlockingPortal]]

tests/dashboard/test_interaction_result_validation.py:417
  /tmp/dashboard-w08-worker2/tests/dashboard/test_interaction_result_validation.py:417: PytestUnknownMarkWarning: Unknown pytest.mark.asyncio - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
    @pytest.mark.asyncio

tests/dashboard/test_interaction_result_validation.py:440
  /tmp/dashboard-w08-worker2/tests/dashboard/test_interaction_result_validation.py:440: PytestUnknownMarkWarning: Unknown pytest.mark.asyncio - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
    @pytest.mark.asyncio

tests/dashboard/test_interactions.py:307
  /tmp/dashboard-w08-worker2/tests/dashboard/test_interactions.py:307: PytestUnknownMarkWarning: Unknown pytest.mark.asyncio - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
    @pytest.mark.asyncio

tests/dashboard/test_interactions.py:339
  /tmp/dashboard-w08-worker2/tests/dashboard/test_interactions.py:339: PytestUnknownMarkWarning: Unknown pytest.mark.asyncio - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
    @pytest.mark.asyncio

tests/dashboard/test_interactions.py:357
  /tmp/dashboard-w08-worker2/tests/dashboard/test_interactions.py:357: PytestUnknownMarkWarning: Unknown pytest.mark.asyncio - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
    @pytest.mark.asyncio

tests/dashboard/test_interactions.py:374
  /tmp/dashboard-w08-worker2/tests/dashboard/test_interactions.py:374: PytestUnknownMarkWarning: Unknown pytest.mark.asyncio - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
    @pytest.mark.asyncio

tests/dashboard/test_interactions.py:389
  /tmp/dashboard-w08-worker2/tests/dashboard/test_interactions.py:389: PytestUnknownMarkWarning: Unknown pytest.mark.asyncio - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
    @pytest.mark.asyncio

tests/dashboard/test_interactions.py:433
  /tmp/dashboard-w08-worker2/tests/dashboard/test_interactions.py:433: PytestUnknownMarkWarning: Unknown pytest.mark.asyncio - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
    @pytest.mark.asyncio

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
--------- generated xml file: /workspace/work/w08-evidence/worker2.xml ---------
=========================== short test summary info ============================
ERROR tests/analytics/test_semantic_api_identity.py - TypeError: model() take...
ERROR tests/dashboard/test_dashboard_api_specification.py
ERROR tests/dashboard/test_dashboard_json_http_specification.py
ERROR tests/dashboard/test_visualization.py - AttributeError: type object 'Se...
ERROR tests/test_semantic_api.py
ERROR tests/test_semantic_json_contract.py
!!!!!!!!!!!!!!!!!!! Interrupted: 6 errors during collection !!!!!!!!!!!!!!!!!!!!
9 warnings, 6 errors in 0.94s
end_utc=2026-12-06T17:44:29Z
pytest_exit_code=2
~~~~

## `worker2-execution.log`

~~~~text
W08 Worker 2 first execution evidence
revision=a105264fa7ecf78b91924e8a1b5f737e63eba58b
start_utc=2026-12-06T17:45:52Z
nodeid_manifest=/tmp/w08-worker2-ids.txt; nodeid_count=278; unique=278
command=xargs -d \n -r -a /tmp/w08-worker2-ids.txt env PYTHONPATH=src UV_CACHE_DIR=/tmp/uv-cache-w08-worker2 uv run --locked --extra dev python -m pytest -q --junitxml=/workspace/work/w08-evidence/worker2-execution.xml
.................FFFF                                                    [100%]
=================================== FAILURES ===================================
____ test_bind_permission_does_not_grant_secret_resolution_across_services _____

    def test_bind_permission_does_not_grant_secret_resolution_across_services() -> None:
        tenant_id = uuid4()
        scope = TenantScope(tenant_id=tenant_id, subject=SUBJECT)
        policy = SyntheticPolicyStore(
            allowed={(tenant_id, SOURCE_ID, CredentialAction.BIND)}
        )
        repository = SyntheticRepository()
        lifecycle = SourceLifecycle(repository=repository, credential_authorizer=policy)
        source = SourceIdentity(source_id=SOURCE_ID, engine="postgresql", secret_ref=SECRET_REF)
    
        created = run(lifecycle.create(scope=scope, identity=source))
        assert created.revision == 1
        assert repository.events[-1].action is SourceAction.CREATED
    
        resolver = SyntheticResolver()
        connections: list[str] = []
    
        async def connect(conninfo: str):
            connections.append(conninfo)
            raise AssertionError("connection must not open without RESOLVE permission")
    
        connector = PostgresConnector(
            secrets=resolver,
            credential_authorizer=policy,
            connect=connect,
        )
        with pytest.raises(ConnectorError) as denied:
            run(
                connector.read_page(
                    source,
                    scope=scope,
                    source_revision=created.revision,
                    query=MetadataRequest(schema_name="public"),
                    page_token=None,
                    limits=ConnectorLimits(),
                )
            )
    
>       assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
E       AssertionError: assert <ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'> is <ConnectorErrorCode.PERMISSION_DENIED: 'CONNECTOR_PERMISSION_DENIED'>
E        +  where <ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'> = ConnectorError(code=<ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'>, retryable=False, details={}).code
E        +    where ConnectorError(code=<ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'>, retryable=False, details={}) = <ExceptionInfo ConnectorError(code=<ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'>, retryable=False, details={}) tblen=6>.value
E        +  and   <ConnectorErrorCode.PERMISSION_DENIED: 'CONNECTOR_PERMISSION_DENIED'> = ConnectorErrorCode.PERMISSION_DENIED

tests/test_tenant_authorization_integration.py:119: AssertionError
________ test_other_tenant_cannot_use_a_source_created_for_same_subject ________

    def test_other_tenant_cannot_use_a_source_created_for_same_subject() -> None:
        owner_tenant, other_tenant = uuid4(), uuid4()
        owner_scope = TenantScope(tenant_id=owner_tenant, subject=SUBJECT)
        other_scope = TenantScope(tenant_id=other_tenant, subject=SUBJECT)
        policy = SyntheticPolicyStore(
            allowed={(owner_tenant, SOURCE_ID, CredentialAction.BIND),
                     (owner_tenant, SOURCE_ID, CredentialAction.RESOLVE)}
        )
        repository = SyntheticRepository()
        lifecycle = SourceLifecycle(repository=repository, credential_authorizer=policy)
        source = SourceIdentity(source_id=SOURCE_ID, engine="postgresql", secret_ref=SECRET_REF)
        created = run(lifecycle.create(scope=owner_scope, identity=source))
        resolver = SyntheticResolver()
        connections: list[str] = []
    
        async def connect(conninfo: str):
            connections.append(conninfo)
            raise AssertionError("foreign tenant must not open a connection")
    
        connector = PostgresConnector(secrets=resolver, credential_authorizer=policy, connect=connect)
        with pytest.raises(ConnectorError) as denied:
            run(
                connector.read_page(
                    source,
                    scope=other_scope,
                    source_revision=created.revision,
                    query=MetadataRequest(schema_name="public"),
                    page_token=None,
                    limits=ConnectorLimits(),
                )
            )
    
>       assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
E       AssertionError: assert <ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'> is <ConnectorErrorCode.PERMISSION_DENIED: 'CONNECTOR_PERMISSION_DENIED'>
E        +  where <ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'> = ConnectorError(code=<ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'>, retryable=False, details={}).code
E        +    where ConnectorError(code=<ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'>, retryable=False, details={}) = <ExceptionInfo ConnectorError(code=<ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'>, retryable=False, details={}) tblen=6>.value
E        +  and   <ConnectorErrorCode.PERMISSION_DENIED: 'CONNECTOR_PERMISSION_DENIED'> = ConnectorErrorCode.PERMISSION_DENIED

tests/test_tenant_authorization_integration.py:163: AssertionError
________ test_revoked_permission_is_rechecked_before_secret_resolution _________

    def test_revoked_permission_is_rechecked_before_secret_resolution() -> None:
        tenant_id = uuid4()
        scope = TenantScope(tenant_id=tenant_id, subject=SUBJECT)
        policy = SyntheticPolicyStore(
            allowed={(tenant_id, SOURCE_ID, CredentialAction.BIND),
                     (tenant_id, SOURCE_ID, CredentialAction.RESOLVE)}
        )
        repository = SyntheticRepository()
        lifecycle = SourceLifecycle(repository=repository, credential_authorizer=policy)
        source = SourceIdentity(source_id=SOURCE_ID, engine="postgresql", secret_ref=SECRET_REF)
        created = run(lifecycle.create(scope=scope, identity=source))
        policy.allowed.remove((tenant_id, SOURCE_ID, CredentialAction.RESOLVE))
    
        resolver = SyntheticResolver()
        connector = PostgresConnector(
            secrets=resolver,
            credential_authorizer=policy,
            connect=lambda _: pytest.fail("revoked permission must prevent connection"),
        )
        with pytest.raises(ConnectorError) as denied:
            run(
                connector.read_page(
                    source,
                    scope=scope,
                    source_revision=created.revision,
                    query=MetadataRequest(schema_name="public"),
                    page_token=None,
                    limits=ConnectorLimits(),
                )
            )
    
>       assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
E       AssertionError: assert <ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'> is <ConnectorErrorCode.PERMISSION_DENIED: 'CONNECTOR_PERMISSION_DENIED'>
E        +  where <ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'> = ConnectorError(code=<ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'>, retryable=False, details={}).code
E        +    where ConnectorError(code=<ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'>, retryable=False, details={}) = <ExceptionInfo ConnectorError(code=<ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'>, retryable=False, details={}) tblen=6>.value
E        +  and   <ConnectorErrorCode.PERMISSION_DENIED: 'CONNECTOR_PERMISSION_DENIED'> = ConnectorErrorCode.PERMISSION_DENIED

tests/test_tenant_authorization_integration.py:203: AssertionError
__ test_authorization_service_failure_denies_connector_without_secret_access ___

    def test_authorization_service_failure_denies_connector_without_secret_access() -> None:
        tenant_id = uuid4()
        scope = TenantScope(tenant_id=tenant_id, subject=SUBJECT)
    
        class FailingOnResolvePolicy(SyntheticPolicyStore):
            async def is_authorized(self, *, scope, source_id, secret_ref, action) -> bool:
                if action is CredentialAction.RESOLVE:
                    raise RuntimeError("synthetic policy backend detail")
                return await super().is_authorized(
                    scope=scope, source_id=source_id, secret_ref=secret_ref, action=action
                )
    
        policy = FailingOnResolvePolicy(
            allowed={(tenant_id, SOURCE_ID, CredentialAction.BIND)}
        )
        repository = SyntheticRepository()
        lifecycle = SourceLifecycle(repository=repository, credential_authorizer=policy)
        source = SourceIdentity(source_id=SOURCE_ID, engine="postgresql", secret_ref=SECRET_REF)
        created = run(lifecycle.create(scope=scope, identity=source))
        resolver = SyntheticResolver()
        connector = PostgresConnector(
            secrets=resolver,
            credential_authorizer=policy,
            connect=lambda _: pytest.fail("authorization backend failure must prevent connection"),
        )
    
        with pytest.raises(ConnectorError) as denied:
            run(
                connector.read_page(
                    source,
                    scope=scope,
                    source_revision=created.revision,
                    query=MetadataRequest(schema_name="public"),
                    page_token=None,
                    limits=ConnectorLimits(),
                )
            )
    
>       assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
E       AssertionError: assert <ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'> is <ConnectorErrorCode.PERMISSION_DENIED: 'CONNECTOR_PERMISSION_DENIED'>
E        +  where <ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'> = ConnectorError(code=<ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'>, retryable=False, details={}).code
E        +    where ConnectorError(code=<ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'>, retryable=False, details={}) = <ExceptionInfo ConnectorError(code=<ConnectorErrorCode.UNSUPPORTED_CAPABILITY: 'CONNECTOR_UNSUPPORTED_CAPABILITY'>, retryable=False, details={}) tblen=6>.value
E        +  and   <ConnectorErrorCode.PERMISSION_DENIED: 'CONNECTOR_PERMISSION_DENIED'> = ConnectorErrorCode.PERMISSION_DENIED

tests/test_tenant_authorization_integration.py:245: AssertionError
---- generated xml file: /workspace/work/w08-evidence/worker2-execution.xml ----
=========================== short test summary info ============================
FAILED tests/test_tenant_authorization_integration.py::test_bind_permission_does_not_grant_secret_resolution_across_services
FAILED tests/test_tenant_authorization_integration.py::test_other_tenant_cannot_use_a_source_created_for_same_subject
FAILED tests/test_tenant_authorization_integration.py::test_revoked_permission_is_rechecked_before_secret_resolution
FAILED tests/test_tenant_authorization_integration.py::test_authorization_service_failure_denies_connector_without_secret_access
4 failed, 17 passed in 0.20s
end_utc=2026-12-06T17:45:52Z
pytest_exit_code=123
~~~~

## `worker2-remaining.log`

~~~~text
W08 Worker 2 remaining first execution evidence
revision=a105264fa7ecf78b91924e8a1b5f737e63eba58b
start_utc=2026-12-06T17:46:36Z
nodeid_manifest=/tmp/w08-worker2-remaining-ids.txt; nodeid_count=257; unique=257; previous_ids_excluded=21
command=xargs -d \n -r -a /tmp/w08-worker2-remaining-ids.txt env PYTHONPATH=src UV_CACHE_DIR=/tmp/uv-cache-w08-worker2 uv run --locked --extra dev python -m pytest -q --junitxml=/workspace/work/w08-evidence/worker2-remaining.xml
.........FF..................................F..........FFFFFFFFFFF.FFFF [ 28%]
FFFFFFFFFFFF..........................................FFFFFFF..F........ [ 56%]
..............FFFF...................................sssssss.sF..F...... [ 84%]
........................................F                                [100%]
=================================== FAILURES ===================================
_______ test_grant_is_bound_to_tenant_exact_dataset_revision_and_action ________

    def test_grant_is_bound_to_tenant_exact_dataset_revision_and_action() -> None:
        authorized = grant()
        assert_authorized(
            grant=authorized,
            scope=TENANT_A,
            dataset=DATASET_A,
            action=AccessAction.QUERY,
        )
    
        with pytest.raises(AuthorizationDenied, match="ANALYTICS_ACCESS_DENIED"):
            assert_authorized(
                grant=authorized,
                scope=TENANT_B,
                dataset=DATASET_A,
                action=AccessAction.QUERY,
            )
    
        newer_source = DATASET_A.model_copy(update={"source_revision": 4})
        with pytest.raises(AuthorizationDenied):
            assert_authorized(
                grant=authorized,
                scope=TENANT_A,
                dataset=newer_source,
                action=AccessAction.QUERY,
            )
    
        read_only = grant(actions=frozenset({AccessAction.READ}))
        with pytest.raises(AuthorizationDenied):
            assert_authorized(
                grant=read_only,
                scope=TENANT_A,
                dataset=DATASET_A,
                action=AccessAction.WRITE_ANALYTICAL,
            )
        with pytest.raises(AuthorizationDenied):
            validate_query_request(
                scope=TENANT_A,
                grant=read_only,
>               request=query(),
                control=control(),
            )

tests/analytics/test_contracts.py:235: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def query(*, page_size: int = 2, filters: tuple[FieldComparison, ...] = ()) -> AnalyticsQuery:
        return AnalyticsQuery(
            dataset=DATASET_A,
            field_ids=("metric-a", "metric-b"),
            filters=filters,
>           order_by=(SortField(field_id="metric-a", direction="asc"),),
            page_size=page_size,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_contracts.py:99: ValidationError
_______ test_structured_query_rejects_unbounded_or_non_identifier_inputs _______

    def test_structured_query_rejects_unbounded_or_non_identifier_inputs() -> None:
>       request = query(
            filters=(FieldComparison(field_id="metric-a", operator=FilterOperator.EQ, operand=0),)
        )

tests/analytics/test_contracts.py:241: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def query(*, page_size: int = 2, filters: tuple[FieldComparison, ...] = ()) -> AnalyticsQuery:
        return AnalyticsQuery(
            dataset=DATASET_A,
            field_ids=("metric-a", "metric-b"),
            filters=filters,
>           order_by=(SortField(field_id="metric-a", direction="asc"),),
            page_size=page_size,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_contracts.py:99: ValidationError
__ test_json_filter_uses_declared_scalar_type[text-2026-01-01-2026-01-01-str] __

kind = 'text', wire = '2026-01-01', expected = '2026-01-01'
expected_type = <class 'str'>

    @pytest.mark.parametrize(
        ("kind", "wire", "expected", "expected_type"),
        [
            ("date", "2026-01-01", date(2026, 1, 1), date),
            ("datetime", "2026-01-01T00:00:00Z", datetime(2026, 1, 1, tzinfo=timezone.utc), datetime),
            ("decimal", "0.1234567890123456789", Decimal("0.1234567890123456789"), Decimal),
            ("text", "2026-01-01", "2026-01-01", str),
        ],
    )
    def test_json_filter_uses_declared_scalar_type(kind, wire, expected, expected_type):
        item = KpiFilter.model_validate_json(json.dumps({
            "dimension_id": "dimension.key", "value_type": kind, "operator": "eq", "value": wire
        }))
        assert type(item.value) is expected_type
        assert item.value == expected
        assert KpiFilter.model_validate_json(item.model_dump_json()) == item
>       membership = KpiFilter.model_validate_json(json.dumps({
            "dimension_id": "dimension.key", "value_type": kind, "operator": "in", "value": [wire, wire]
        }))
E       pydantic_core._pydantic_core.ValidationError: 8 validation errors for KpiFilter
E       value.str
E         Input should be a valid string [type=string_type, input_value=['2026-01-01', '2026-01-01'], input_type=list]
E           For further information visit https://errors.pydantic.dev/2.14/v/string_type
E       value.int
E         Input should be a valid integer [type=int_type, input_value=['2026-01-01', '2026-01-01'], input_type=list]
E           For further information visit https://errors.pydantic.dev/2.14/v/int_type
E       value.float
E         Input should be a valid number [type=float_type, input_value=['2026-01-01', '2026-01-01'], input_type=list]
E           For further information visit https://errors.pydantic.dev/2.14/v/float_type
E       value.bool
E         Input should be a valid boolean [type=bool_type, input_value=['2026-01-01', '2026-01-01'], input_type=list]
E           For further information visit https://errors.pydantic.dev/2.14/v/bool_type
E       value.decimal
E         Input should be an instance of Decimal [type=is_instance_of, input_value=['2026-01-01', '2026-01-01'], input_type=list]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of
E       value.date
E         Input should be a valid date [type=date_type, input_value=['2026-01-01', '2026-01-01'], input_type=list]
E           For further information visit https://errors.pydantic.dev/2.14/v/date_type
E       value.datetime
E         Input should be a valid datetime [type=datetime_type, input_value=['2026-01-01', '2026-01-01'], input_type=list]
E           For further information visit https://errors.pydantic.dev/2.14/v/datetime_type
E       value.`tuple[union[str,int,float,bool,decimal,date,datetime], ...]`
E         Input should be a valid array [type=tuple_type, input_value=['2026-01-01', '2026-01-01'], input_type=list]
E           For further information visit https://errors.pydantic.dev/2.14/v/tuple_type

tests/analytics/test_kpi.py:225: ValidationError
____ test_query_returns_explicit_page_and_signed_context_bound_continuation ____

    def test_query_returns_explicit_page_and_signed_context_bound_continuation():
        first = page(rows=(row("row-1", value=0), row("row-2", value=8)), cursor="synthetic-store-position-2")
        second = page(rows=(row("row-3", value=12, second_state=AnalyticsValueState.MISSING),))
        executor = FakeExecutor(first, second)
        query_service = service(executor)
    
        async def scenario():
            first_result = await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
            assert first_result.rows[0].fields[0].cell.state is AnalyticsValueState.VALUE
            assert first_result.rows[0].fields[0].cell.value == 0
            assert first_result.rows[0].fields[1].cell.state is AnalyticsValueState.NULL
            assert first_result.next_cursor is not None
            assert first_result.next_cursor != "synthetic-store-position-2"
    
            second_result = await query_service.execute_page(
                scope=TENANT_A,
                request=request(cursor=first_result.next_cursor),
                control=control(),
            )
            assert [item.row_id for item in second_result.rows] == ["row-3"]
            assert second_result.rows[0].fields[1].cell.state is AnalyticsValueState.MISSING
            assert second_result.next_cursor is None
            assert executor.requests[1].cursor == "synthetic-store-position-2"
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:208: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:191: in scenario
    first_result = await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
______________ test_authorization_denial_does_not_dispatch_query _______________

    def test_authorization_denial_does_not_dispatch_query():
        executor = FakeExecutor(page(rows=(row("row-1"),)))
        authorization = FakeAuthorization(denied=True)
        query_service = service(executor, authorization=authorization)
    
        async def scenario():
            with pytest.raises(AuthorizationDenied):
                await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
            assert authorization.calls
            assert executor.requests == []
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:222: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:218: in scenario
    await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
_______ test_revocation_during_execution_prevents_returning_fetched_rows _______

    def test_revocation_during_execution_prevents_returning_fetched_rows():
        class RevokesAfterDispatch(FakeAuthorization):
            async def authorize(self, *, scope, dataset, action, control):
                self.calls.append((scope, dataset, action))
                revision = 3 if len(self.calls) == 1 else 4
                return AccessGrant(
                    scope=scope,
                    dataset=dataset,
                    actions=frozenset({AccessAction.QUERY}),
                    grant_id=f"grant-rev-{revision}",
                    authorization_revision=revision,
                )
    
        executor = FakeExecutor(page(rows=(row("row-private"),)))
        authorization = RevokesAfterDispatch()
        query_service = service(executor, authorization=authorization)
    
        async def scenario():
            with pytest.raises(AuthorizationDenied):
                await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
            assert len(authorization.calls) == 2
            assert len(executor.requests) == 1
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:248: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:244: in scenario
    await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
_____ test_cursor_replay_or_context_mismatch_fails_before_storage[tamper] ______

cursor_change = 'tamper'

    @pytest.mark.parametrize("cursor_change", ["tamper", "query", "page_size", "tenant"])
    def test_cursor_replay_or_context_mismatch_fails_before_storage(cursor_change):
        first_executor = FakeExecutor(page(rows=(row("row-1"),), cursor="storage-cursor"))
        first_service = service(first_executor)
    
        async def scenario():
            first_page = await first_service.execute_page(scope=TENANT_A, request=request(), control=control())
            cursor = first_page.next_cursor
            assert cursor
            scope = TENANT_A
            next_request = request(cursor=cursor)
            if cursor_change == "tamper":
                version, payload, signature = cursor.split(".")
                changed_payload = ("A" if payload[0] != "A" else "B") + payload[1:]
                next_request = request(cursor=f"{version}.{changed_payload}.{signature}")
            elif cursor_change == "query":
                next_request = request(
                    cursor=cursor,
                    order_by=(SortField(field_id="metric-b", direction="asc"),),
                )
            elif cursor_change == "page_size":
                next_request = request(cursor=cursor, page_size=1)
            else:
                scope = TENANT_B
            replay_executor = FakeExecutor(page(rows=(row("row-2"),)))
            replay_service = service(replay_executor, authorization=FakeAuthorization(scope=scope))
            with pytest.raises(QueryExecutionError) as raised:
                await replay_service.execute_page(scope=scope, request=next_request, control=control())
            assert raised.value.code is QueryExecutionCode.INVALID_CURSOR
            assert replay_executor.requests == []
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:282: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:257: in scenario
    first_page = await first_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
______ test_cursor_replay_or_context_mismatch_fails_before_storage[query] ______

cursor_change = 'query'

    @pytest.mark.parametrize("cursor_change", ["tamper", "query", "page_size", "tenant"])
    def test_cursor_replay_or_context_mismatch_fails_before_storage(cursor_change):
        first_executor = FakeExecutor(page(rows=(row("row-1"),), cursor="storage-cursor"))
        first_service = service(first_executor)
    
        async def scenario():
            first_page = await first_service.execute_page(scope=TENANT_A, request=request(), control=control())
            cursor = first_page.next_cursor
            assert cursor
            scope = TENANT_A
            next_request = request(cursor=cursor)
            if cursor_change == "tamper":
                version, payload, signature = cursor.split(".")
                changed_payload = ("A" if payload[0] != "A" else "B") + payload[1:]
                next_request = request(cursor=f"{version}.{changed_payload}.{signature}")
            elif cursor_change == "query":
                next_request = request(
                    cursor=cursor,
                    order_by=(SortField(field_id="metric-b", direction="asc"),),
                )
            elif cursor_change == "page_size":
                next_request = request(cursor=cursor, page_size=1)
            else:
                scope = TENANT_B
            replay_executor = FakeExecutor(page(rows=(row("row-2"),)))
            replay_service = service(replay_executor, authorization=FakeAuthorization(scope=scope))
            with pytest.raises(QueryExecutionError) as raised:
                await replay_service.execute_page(scope=scope, request=next_request, control=control())
            assert raised.value.code is QueryExecutionCode.INVALID_CURSOR
            assert replay_executor.requests == []
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:282: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:257: in scenario
    first_page = await first_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
____ test_cursor_replay_or_context_mismatch_fails_before_storage[page_size] ____

cursor_change = 'page_size'

    @pytest.mark.parametrize("cursor_change", ["tamper", "query", "page_size", "tenant"])
    def test_cursor_replay_or_context_mismatch_fails_before_storage(cursor_change):
        first_executor = FakeExecutor(page(rows=(row("row-1"),), cursor="storage-cursor"))
        first_service = service(first_executor)
    
        async def scenario():
            first_page = await first_service.execute_page(scope=TENANT_A, request=request(), control=control())
            cursor = first_page.next_cursor
            assert cursor
            scope = TENANT_A
            next_request = request(cursor=cursor)
            if cursor_change == "tamper":
                version, payload, signature = cursor.split(".")
                changed_payload = ("A" if payload[0] != "A" else "B") + payload[1:]
                next_request = request(cursor=f"{version}.{changed_payload}.{signature}")
            elif cursor_change == "query":
                next_request = request(
                    cursor=cursor,
                    order_by=(SortField(field_id="metric-b", direction="asc"),),
                )
            elif cursor_change == "page_size":
                next_request = request(cursor=cursor, page_size=1)
            else:
                scope = TENANT_B
            replay_executor = FakeExecutor(page(rows=(row("row-2"),)))
            replay_service = service(replay_executor, authorization=FakeAuthorization(scope=scope))
            with pytest.raises(QueryExecutionError) as raised:
                await replay_service.execute_page(scope=scope, request=next_request, control=control())
            assert raised.value.code is QueryExecutionCode.INVALID_CURSOR
            assert replay_executor.requests == []
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:282: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:257: in scenario
    first_page = await first_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
_____ test_cursor_replay_or_context_mismatch_fails_before_storage[tenant] ______

cursor_change = 'tenant'

    @pytest.mark.parametrize("cursor_change", ["tamper", "query", "page_size", "tenant"])
    def test_cursor_replay_or_context_mismatch_fails_before_storage(cursor_change):
        first_executor = FakeExecutor(page(rows=(row("row-1"),), cursor="storage-cursor"))
        first_service = service(first_executor)
    
        async def scenario():
            first_page = await first_service.execute_page(scope=TENANT_A, request=request(), control=control())
            cursor = first_page.next_cursor
            assert cursor
            scope = TENANT_A
            next_request = request(cursor=cursor)
            if cursor_change == "tamper":
                version, payload, signature = cursor.split(".")
                changed_payload = ("A" if payload[0] != "A" else "B") + payload[1:]
                next_request = request(cursor=f"{version}.{changed_payload}.{signature}")
            elif cursor_change == "query":
                next_request = request(
                    cursor=cursor,
                    order_by=(SortField(field_id="metric-b", direction="asc"),),
                )
            elif cursor_change == "page_size":
                next_request = request(cursor=cursor, page_size=1)
            else:
                scope = TENANT_B
            replay_executor = FakeExecutor(page(rows=(row("row-2"),)))
            replay_service = service(replay_executor, authorization=FakeAuthorization(scope=scope))
            with pytest.raises(QueryExecutionError) as raised:
                await replay_service.execute_page(scope=scope, request=next_request, control=control())
            assert raised.value.code is QueryExecutionCode.INVALID_CURSOR
            assert replay_executor.requests == []
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:282: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:257: in scenario
    first_page = await first_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
__________ test_expired_cursor_is_rejected_after_fresh_authorization ___________

    def test_expired_cursor_is_rejected_after_fresh_authorization():
        initial = FakeExecutor(page(rows=(row("row-1"),), cursor="storage-cursor"))
        initial_service = service(initial, clock=lambda: 100)
    
        async def scenario():
            result = await initial_service.execute_page(scope=TENANT_A, request=request(), control=control())
            expired_service = service(FakeExecutor(page(rows=(row("row-2"),))), clock=lambda: 1000)
            with pytest.raises(QueryExecutionError) as raised:
                await expired_service.execute_page(
                    scope=TENANT_A,
                    request=request(cursor=result.next_cursor),
                    control=control(),
                )
            assert raised.value.code is QueryExecutionCode.INVALID_CURSOR
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:300: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:290: in scenario
    result = await initial_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
________ test_authorization_revision_change_invalidates_existing_cursor ________

    def test_authorization_revision_change_invalidates_existing_cursor():
        first_service = service(FakeExecutor(page(rows=(row("row-1"),), cursor="storage-cursor")))
    
        class NewGrantAuthorization(FakeAuthorization):
            async def authorize(self, *, scope, dataset, action, control):
                self.calls.append((scope, dataset, action))
                return AccessGrant(
                    scope=scope,
                    dataset=dataset,
                    actions=frozenset({AccessAction.QUERY}),
                    grant_id="grant-synthetic-stable",
                    authorization_revision=4,
                )
    
        async def scenario():
            result = await first_service.execute_page(scope=TENANT_A, request=request(), control=control())
            executor = FakeExecutor(page(rows=(row("row-2"),)))
            next_service = service(executor, authorization=NewGrantAuthorization())
            with pytest.raises(QueryExecutionError) as raised:
                await next_service.execute_page(
                    scope=TENANT_A,
                    request=request(cursor=result.next_cursor),
                    control=control(),
                )
            assert raised.value.code is QueryExecutionCode.INVALID_CURSOR
            assert executor.requests == []
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:330: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:318: in scenario
    result = await first_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
_____ test_provider_cannot_return_wrong_dataset_or_exceed_row_page_bounds ______

    def test_provider_cannot_return_wrong_dataset_or_exceed_row_page_bounds():
        wrong_dataset = DATASET.model_copy(update={"source_revision": 5})
        mismatch_service = service(FakeExecutor(page(rows=(row("row-1"),), dataset=wrong_dataset)))
        oversized_service = service(FakeExecutor(page(rows=(row("a"), row("b"), row("c")))))
    
        async def scenario():
            with pytest.raises(ContractViolation) as mismatch:
                await mismatch_service.execute_page(scope=TENANT_A, request=request(), control=control())
            assert mismatch.value.code is ContractViolationCode.RESOURCE_MISMATCH
            with pytest.raises(ContractViolation) as oversized:
                await oversized_service.execute_page(scope=TENANT_A, request=request(), control=control())
            assert oversized.value.code is ContractViolationCode.RESULT_LIMIT
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:346: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:340: in scenario
    await mismatch_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
__ test_cumulative_row_cap_fails_explicitly_instead_of_dropping_continuation ___

    def test_cumulative_row_cap_fails_explicitly_instead_of_dropping_continuation():
        executor = FakeExecutor(
            page(rows=(row("row-1"), row("row-2")), cursor="storage-cursor-2"),
            page(rows=(row("row-3"), row("row-4"))),
        )
        query_service = service(executor)
    
        async def scenario():
            first_result = await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
            with pytest.raises(ContractViolation) as raised:
                await query_service.execute_page(
                    scope=TENANT_A,
                    request=request(cursor=first_result.next_cursor),
                    control=control(),
                )
            assert raised.value.code is ContractViolationCode.RESULT_LIMIT
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:366: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:357: in scenario
    first_result = await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
__________ test_continuation_must_advance_and_include_progress[rows0] __________

rows = ()

    @pytest.mark.parametrize("rows", [(), (row("row-1"),)])
    def test_continuation_must_advance_and_include_progress(rows):
        executor = FakeExecutor(page(rows=rows, cursor="storage-cursor"))
        query_service = service(executor)
    
        async def scenario():
            # Use a genuinely signed cursor from a previous page so the service
            # can compare the provider continuation with its prior position.
            first_executor = FakeExecutor(page(rows=(row("seed"),), cursor="storage-cursor"))
            seed_service = service(first_executor)
            seed = await seed_service.execute_page(scope=TENANT_A, request=request(), control=control())
            executor.pages[0] = page(rows=rows, cursor="storage-cursor")
            with pytest.raises(ContractViolation) as raised:
                await query_service.execute_page(
                    scope=TENANT_A,
                    request=request(cursor=seed.next_cursor),
                    control=control(),
                )
            assert raised.value.code is ContractViolationCode.RESULT_SHAPE
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:405: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:395: in scenario
    seed = await seed_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
__________ test_continuation_must_advance_and_include_progress[rows1] __________

rows = (StoredAnalyticsRow(row_id='row-1', fields=(AnalyticsFieldValue(field_id='metric-a', cell=AnalyticsCell(state=<Analyti...'metric-b', cell=AnalyticsCell(state=<AnalyticsValueState.NULL: 'null'>, value=None, issue=None, observed_at=None)))),)

    @pytest.mark.parametrize("rows", [(), (row("row-1"),)])
    def test_continuation_must_advance_and_include_progress(rows):
        executor = FakeExecutor(page(rows=rows, cursor="storage-cursor"))
        query_service = service(executor)
    
        async def scenario():
            # Use a genuinely signed cursor from a previous page so the service
            # can compare the provider continuation with its prior position.
            first_executor = FakeExecutor(page(rows=(row("seed"),), cursor="storage-cursor"))
            seed_service = service(first_executor)
            seed = await seed_service.execute_page(scope=TENANT_A, request=request(), control=control())
            executor.pages[0] = page(rows=rows, cursor="storage-cursor")
            with pytest.raises(ContractViolation) as raised:
                await query_service.execute_page(
                    scope=TENANT_A,
                    request=request(cursor=seed.next_cursor),
                    control=control(),
                )
            assert raised.value.code is ContractViolationCode.RESULT_SHAPE
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:405: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:395: in scenario
    seed = await seed_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
______ test_final_signed_cursor_bytes_are_counted_against_response_limit _______

    def test_final_signed_cursor_bytes_are_counted_against_response_limit():
        executor = FakeExecutor(page(rows=(row("row-1"),), cursor="store-cursor"))
        query_service = service(executor)
    
        async def scenario():
            with pytest.raises(ContractViolation) as raised:
                await query_service.execute_page(
                    scope=TENANT_A,
                    request=request(),
                    control=control(max_bytes=700),
                )
            assert raised.value.code is ContractViolationCode.RESULT_LIMIT
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:421: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:416: in scenario
    request=request(),
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
___________ test_stale_partial_and_unavailable_states_are_preserved ____________

    def test_stale_partial_and_unavailable_states_are_preserved():
        partial_row = StoredAnalyticsRow(
            row_id="row-stale",
            fields=(
                AnalyticsFieldValue(field_id="metric-a", cell=AnalyticsCell.present(4)),
                AnalyticsFieldValue(
                    field_id="metric-b",
                    cell=AnalyticsCell(
                        state=AnalyticsValueState.STALE,
                        value=5,
                        issue=QueryIssue.SOURCE_STALE,
                        observed_at=datetime(2026, 12, 4, tzinfo=timezone.utc),
                    ),
                ),
            ),
        )
        partial = page(rows=(partial_row,), status=AnalyticsQueryStatus.PARTIAL, issues=(QueryIssue.SOURCE_STALE,))
        unavailable = page(status=AnalyticsQueryStatus.UNAVAILABLE, issues=(QueryIssue.SOURCE_UNAVAILABLE,))
        query_service = service(FakeExecutor(partial, unavailable))
    
        async def scenario():
            partial_result = await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
            assert partial_result.status is AnalyticsQueryStatus.PARTIAL
            assert partial_result.issues == (QueryIssue.SOURCE_STALE,)
            unavailable_result = await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
            assert unavailable_result.status is AnalyticsQueryStatus.UNAVAILABLE
            assert unavailable_result.issues == (QueryIssue.SOURCE_UNAVAILABLE,)
            assert unavailable_result.rows == ()
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:453: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:445: in scenario
    partial_result = await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
________ test_timeout_cancels_storage_and_returns_stable_deadline_error ________

    def test_timeout_cancels_storage_and_returns_stable_deadline_error():
        executor = FakeExecutor()
        executor.never.set()
        query_service = service(executor)
    
        async def scenario():
            with pytest.raises(QueryExecutionError) as raised:
                await query_service.execute_page(
                    scope=TENANT_A,
                    request=request(),
                    control=control(deadline_seconds=0.01),
                )
            assert raised.value.code is QueryExecutionCode.DEADLINE_EXCEEDED
            assert executor.cancelled
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:471: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:465: in scenario
    request=request(),
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
___ test_nonsettling_executor_is_fenced_and_holds_its_slot_until_settlement ____

    def test_nonsettling_executor_is_fenced_and_holds_its_slot_until_settlement():
        executor = FakeExecutor(page(rows=(row("late-row"),)))
        executor.never.set()
        executor.suppress_cancellation = True
        authorization = FakeAuthorization()
>       query_service = service(
            executor,
            authorization=authorization,
            max_concurrent_per_tenant=1,
            max_concurrent_per_source=1,
            max_concurrent_total=1,
            cancellation_grace_seconds=0.01,
        )
E       TypeError: service() got an unexpected keyword argument 'cancellation_grace_seconds'

tests/analytics/test_query_execution.py:479: TypeError
_ test_caller_cancellation_of_nonsettling_executor_returns_promptly_and_keeps_slot _

    def test_caller_cancellation_of_nonsettling_executor_returns_promptly_and_keeps_slot():
        executor = FakeExecutor(page(rows=(row("late-row"),)))
        executor.never.set()
        executor.suppress_cancellation = True
>       query_service = service(
            executor,
            max_concurrent_per_tenant=1,
            max_concurrent_per_source=1,
            max_concurrent_total=1,
            cancellation_grace_seconds=0.01,
        )
E       TypeError: service() got an unexpected keyword argument 'cancellation_grace_seconds'

tests/analytics/test_query_execution.py:517: TypeError
________ test_authorization_timeout_fails_closed_without_query_dispatch ________

    def test_authorization_timeout_fails_closed_without_query_dispatch():
        class HangingAuthorization(FakeAuthorization):
            def __init__(self):
                super().__init__()
                self.cancelled = False
    
            async def authorize(self, *, scope, dataset, action, control):
                try:
                    await asyncio.Event().wait()
                except asyncio.CancelledError:
                    self.cancelled = True
                    raise
    
        executor = FakeExecutor(page(rows=(row("row-1"),)))
        authorization = HangingAuthorization()
        query_service = service(executor, authorization=authorization)
    
        async def scenario():
            with pytest.raises(QueryExecutionError) as raised:
                await query_service.execute_page(
                    scope=TENANT_A,
                    request=request(),
                    control=control(deadline_seconds=0.01),
                )
            assert raised.value.code is QueryExecutionCode.DEADLINE_EXCEEDED
            assert authorization.cancelled
            assert executor.requests == []
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:577: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:570: in scenario
    request=request(),
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
__ test_caller_cancellation_cancels_storage_and_never_returns_partial_success __

    def test_caller_cancellation_cancels_storage_and_never_returns_partial_success():
        executor = FakeExecutor()
        executor.never.set()
        query_service = service(executor)
    
        async def scenario():
            task = asyncio.create_task(
                query_service.execute_page(scope=TENANT_A, request=request(), control=control())
            )
            await executor.started.wait()
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            assert executor.cancelled
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:595: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:587: in scenario
    query_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
______________ test_operation_cancellation_signal_cancels_storage ______________

    def test_operation_cancellation_signal_cancels_storage():
        executor = FakeExecutor()
        executor.never.set()
        query_service = service(executor)
        signal = asyncio.Event()
    
        async def scenario():
            task = asyncio.create_task(
                query_service.execute_page(
                    scope=TENANT_A,
                    request=request(),
                    control=control(signal=signal),
                )
            )
            await executor.started.wait()
            signal.set()
            with pytest.raises(asyncio.CancelledError):
                await task
            assert executor.cancelled
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:618: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:608: in scenario
    request=request(),
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
_ test_concurrency_limits_reject_without_queue_and_release_slots[1-2-4-source-other] _

per_tenant = 1, per_source = 2, total = 4, second_source = 'source-other'

    @pytest.mark.parametrize(
        ("per_tenant", "per_source", "total", "second_source"),
        [
            (1, 2, 4, "source-other"),
            (2, 1, 4, "source-synthetic"),
            (2, 2, 1, "source-other"),
        ],
    )
    def test_concurrency_limits_reject_without_queue_and_release_slots(
        per_tenant,
        per_source,
        total,
        second_source,
    ):
        executor = FakeExecutor(page(rows=(row("row-1"),)))
        executor.never.set()
        authorization = FakeAuthorization()
        query_service = service(
            executor,
            authorization=authorization,
            max_concurrent_per_tenant=per_tenant,
            max_concurrent_per_source=per_source,
            max_concurrent_total=total,
        )
    
        async def scenario():
            first = asyncio.create_task(
                query_service.execute_page(scope=TENANT_A, request=request(), control=control())
            )
            await executor.started.wait()
            other_dataset = DATASET.model_copy(update={"source_id": second_source})
            with pytest.raises(QueryExecutionError) as raised:
                await query_service.execute_page(
                    scope=TENANT_A,
                    request=request(dataset=other_dataset),
                    control=control(),
                )
            assert raised.value.code is QueryExecutionCode.CONCURRENCY_LIMIT
            assert len(authorization.calls) == 1
    
            first.cancel()
            with pytest.raises(asyncio.CancelledError):
                await first
            executor.never.clear()
            result = await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
            assert [item.row_id for item in result.rows] == ["row-1"]
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:668: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:648: in scenario
    query_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
_ test_concurrency_limits_reject_without_queue_and_release_slots[2-1-4-source-synthetic] _

per_tenant = 2, per_source = 1, total = 4, second_source = 'source-synthetic'

    @pytest.mark.parametrize(
        ("per_tenant", "per_source", "total", "second_source"),
        [
            (1, 2, 4, "source-other"),
            (2, 1, 4, "source-synthetic"),
            (2, 2, 1, "source-other"),
        ],
    )
    def test_concurrency_limits_reject_without_queue_and_release_slots(
        per_tenant,
        per_source,
        total,
        second_source,
    ):
        executor = FakeExecutor(page(rows=(row("row-1"),)))
        executor.never.set()
        authorization = FakeAuthorization()
        query_service = service(
            executor,
            authorization=authorization,
            max_concurrent_per_tenant=per_tenant,
            max_concurrent_per_source=per_source,
            max_concurrent_total=total,
        )
    
        async def scenario():
            first = asyncio.create_task(
                query_service.execute_page(scope=TENANT_A, request=request(), control=control())
            )
            await executor.started.wait()
            other_dataset = DATASET.model_copy(update={"source_id": second_source})
            with pytest.raises(QueryExecutionError) as raised:
                await query_service.execute_page(
                    scope=TENANT_A,
                    request=request(dataset=other_dataset),
                    control=control(),
                )
            assert raised.value.code is QueryExecutionCode.CONCURRENCY_LIMIT
            assert len(authorization.calls) == 1
    
            first.cancel()
            with pytest.raises(asyncio.CancelledError):
                await first
            executor.never.clear()
            result = await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
            assert [item.row_id for item in result.rows] == ["row-1"]
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:668: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:648: in scenario
    query_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
_ test_concurrency_limits_reject_without_queue_and_release_slots[2-2-1-source-other] _

per_tenant = 2, per_source = 2, total = 1, second_source = 'source-other'

    @pytest.mark.parametrize(
        ("per_tenant", "per_source", "total", "second_source"),
        [
            (1, 2, 4, "source-other"),
            (2, 1, 4, "source-synthetic"),
            (2, 2, 1, "source-other"),
        ],
    )
    def test_concurrency_limits_reject_without_queue_and_release_slots(
        per_tenant,
        per_source,
        total,
        second_source,
    ):
        executor = FakeExecutor(page(rows=(row("row-1"),)))
        executor.never.set()
        authorization = FakeAuthorization()
        query_service = service(
            executor,
            authorization=authorization,
            max_concurrent_per_tenant=per_tenant,
            max_concurrent_per_source=per_source,
            max_concurrent_total=total,
        )
    
        async def scenario():
            first = asyncio.create_task(
                query_service.execute_page(scope=TENANT_A, request=request(), control=control())
            )
            await executor.started.wait()
            other_dataset = DATASET.model_copy(update={"source_id": second_source})
            with pytest.raises(QueryExecutionError) as raised:
                await query_service.execute_page(
                    scope=TENANT_A,
                    request=request(dataset=other_dataset),
                    control=control(),
                )
            assert raised.value.code is QueryExecutionCode.CONCURRENCY_LIMIT
            assert len(authorization.calls) == 1
    
            first.cancel()
            with pytest.raises(asyncio.CancelledError):
                await first
            executor.never.clear()
            result = await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
            assert [item.row_id for item in result.rows] == ["row-1"]
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:668: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:648: in scenario
    query_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
______ test_source_admission_key_is_tenant_scoped_when_source_ids_collide ______

    def test_source_admission_key_is_tenant_scoped_when_source_ids_collide():
        class TenantGatedExecutor:
            def __init__(self):
                self.tenant_a_started = asyncio.Event()
                self.tenant_a_release = asyncio.Event()
                self.tenant_a_finished = False
    
            async def execute(self, *, scope, grant, request, control):
                if scope == TENANT_A:
                    self.tenant_a_started.set()
                    await self.tenant_a_release.wait()
                    self.tenant_a_finished = True
                    return page(rows=(row("tenant-a-row"),), dataset=request.dataset)
                return page(rows=(row("tenant-b-row"),), dataset=request.dataset)
    
        executor = TenantGatedExecutor()
        query_service = service(
            executor,
            authorization=MultiTenantAuthorization(),
            max_concurrent_per_tenant=1,
            max_concurrent_per_source=1,
            max_concurrent_total=2,
        )
        tenant_b_dataset = DATASET.model_copy(update={"dataset_id": "dataset-b-synthetic"})
    
        async def scenario():
            tenant_a_call = asyncio.create_task(
                query_service.execute_page(scope=TENANT_A, request=request(), control=control())
            )
            await executor.tenant_a_started.wait()
    
            # Both tenants deliberately use the same source ID. Tenant A's active
            # slot must not consume tenant B's source-scoped admission capacity.
            tenant_b_result = await query_service.execute_page(
                scope=TENANT_B,
                request=request(dataset=tenant_b_dataset),
                control=control(),
            )
            assert [item.row_id for item in tenant_b_result.rows] == ["tenant-b-row"]
            assert not executor.tenant_a_finished
    
            executor.tenant_a_release.set()
            tenant_a_result = await tenant_a_call
            assert [item.row_id for item in tenant_a_result.rows] == ["tenant-a-row"]
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:716: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:698: in scenario
    query_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
____________ test_executor_exception_is_sanitized_from_public_error ____________

    def test_executor_exception_is_sanitized_from_public_error():
        executor = FakeExecutor()
        executor.fail = RuntimeError("secret://private diagnostic")
        query_service = service(executor)
    
        async def scenario():
            with pytest.raises(QueryExecutionError) as raised:
                await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
            assert raised.value.code is QueryExecutionCode.EXECUTION_UNAVAILABLE
            assert "private diagnostic" not in str(raised.value)
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:730: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:726: in scenario
    await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
________ test_forged_operation_limits_fail_closed_before_authorization _________

    def test_forged_operation_limits_fail_closed_before_authorization():
        executor = FakeExecutor(page(rows=(row("row-1"),)))
        authorization = FakeAuthorization()
        query_service = service(executor, authorization=authorization)
        forged = AnalyticsOperationLimits.model_construct(
            deadline_seconds=10.0,
            max_rows=10_001,
            max_bytes=4096,
            max_page_size=2,
            max_fields=2,
            max_filters=1,
        )
    
        async def scenario():
            with pytest.raises(ContractViolation) as raised:
                await query_service.execute_page(
                    scope=TENANT_A,
                    request=request(),
                    control=AnalyticsOperationControl(limits=forged, cancellation=asyncio.Event()),
                )
            assert raised.value.code is ContractViolationCode.REQUEST_LIMIT
            assert authorization.calls == []
            assert executor.requests == []
    
>       asyncio.run(scenario())

tests/analytics/test_query_execution.py:757: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:195: in run
    return runner.run(main)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/runners.py:118: in run
    return self._loop.run_until_complete(task)
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/asyncio/base_events.py:691: in run_until_complete
    return future.result()
tests/analytics/test_query_execution.py:750: in scenario
    request=request(),
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

    def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
        return AnalyticsQuery(
            dataset=dataset,
            field_ids=field_ids,
>           order_by=(SortField(field_id="metric-a", direction="asc"),) if order_by is None else order_by,
            page_size=page_size,
            cursor=cursor,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_query_execution.py:135: ValidationError
_______________ test_non_finite_numeric_values_are_rejected[nan] _______________

value = nan

    @pytest.mark.parametrize(
        "value",
        [
            float("nan"),
            float("inf"),
            float("-inf"),
            Decimal("NaN"),
            Decimal("Infinity"),
            Decimal("-Infinity"),
        ],
    )
    def test_non_finite_numeric_values_are_rejected(value: float | Decimal) -> None:
        with pytest.raises(ValidationError, match="non-finite"):
>           SemanticResult(
                state=SemanticValueState.VALUE,
                value=value,
                freshness=SemanticFreshness.CURRENT,
                provenance=provenance(),
            )
E           pydantic_core._pydantic_core.ValidationError: 1 validation error for SemanticResult
E           value
E             Value error, analytics float must be finite [type=value_error, input_value=nan, input_type=float]
E               For further information visit https://errors.pydantic.dev/2.14/v/value_error

tests/analytics/test_semantic_result.py:152: ValidationError

During handling of the above exception, another exception occurred:

value = nan

    @pytest.mark.parametrize(
        "value",
        [
            float("nan"),
            float("inf"),
            float("-inf"),
            Decimal("NaN"),
            Decimal("Infinity"),
            Decimal("-Infinity"),
        ],
    )
    def test_non_finite_numeric_values_are_rejected(value: float | Decimal) -> None:
>       with pytest.raises(ValidationError, match="non-finite"):
E       AssertionError: Regex pattern did not match.
E        Regex: 'non-finite'
E        Input: '1 validation error for SemanticResult\nvalue\n  Value error, analytics float must be finite [type=value_error, input_value=nan, input_type=float]\n    For further information visit https://errors.pydantic.dev/2.14/v/value_error'

tests/analytics/test_semantic_result.py:151: AssertionError
_______________ test_non_finite_numeric_values_are_rejected[inf] _______________

value = inf

    @pytest.mark.parametrize(
        "value",
        [
            float("nan"),
            float("inf"),
            float("-inf"),
            Decimal("NaN"),
            Decimal("Infinity"),
            Decimal("-Infinity"),
        ],
    )
    def test_non_finite_numeric_values_are_rejected(value: float | Decimal) -> None:
        with pytest.raises(ValidationError, match="non-finite"):
>           SemanticResult(
                state=SemanticValueState.VALUE,
                value=value,
                freshness=SemanticFreshness.CURRENT,
                provenance=provenance(),
            )
E           pydantic_core._pydantic_core.ValidationError: 1 validation error for SemanticResult
E           value
E             Value error, analytics float must be finite [type=value_error, input_value=inf, input_type=float]
E               For further information visit https://errors.pydantic.dev/2.14/v/value_error

tests/analytics/test_semantic_result.py:152: ValidationError

During handling of the above exception, another exception occurred:

value = inf

    @pytest.mark.parametrize(
        "value",
        [
            float("nan"),
            float("inf"),
            float("-inf"),
            Decimal("NaN"),
            Decimal("Infinity"),
            Decimal("-Infinity"),
        ],
    )
    def test_non_finite_numeric_values_are_rejected(value: float | Decimal) -> None:
>       with pytest.raises(ValidationError, match="non-finite"):
E       AssertionError: Regex pattern did not match.
E        Regex: 'non-finite'
E        Input: '1 validation error for SemanticResult\nvalue\n  Value error, analytics float must be finite [type=value_error, input_value=inf, input_type=float]\n    For further information visit https://errors.pydantic.dev/2.14/v/value_error'

tests/analytics/test_semantic_result.py:151: AssertionError
______________ test_non_finite_numeric_values_are_rejected[-inf] _______________

value = -inf

    @pytest.mark.parametrize(
        "value",
        [
            float("nan"),
            float("inf"),
            float("-inf"),
            Decimal("NaN"),
            Decimal("Infinity"),
            Decimal("-Infinity"),
        ],
    )
    def test_non_finite_numeric_values_are_rejected(value: float | Decimal) -> None:
        with pytest.raises(ValidationError, match="non-finite"):
>           SemanticResult(
                state=SemanticValueState.VALUE,
                value=value,
                freshness=SemanticFreshness.CURRENT,
                provenance=provenance(),
            )
E           pydantic_core._pydantic_core.ValidationError: 1 validation error for SemanticResult
E           value
E             Value error, analytics float must be finite [type=value_error, input_value=-inf, input_type=float]
E               For further information visit https://errors.pydantic.dev/2.14/v/value_error

tests/analytics/test_semantic_result.py:152: ValidationError

During handling of the above exception, another exception occurred:

value = -inf

    @pytest.mark.parametrize(
        "value",
        [
            float("nan"),
            float("inf"),
            float("-inf"),
            Decimal("NaN"),
            Decimal("Infinity"),
            Decimal("-Infinity"),
        ],
    )
    def test_non_finite_numeric_values_are_rejected(value: float | Decimal) -> None:
>       with pytest.raises(ValidationError, match="non-finite"):
E       AssertionError: Regex pattern did not match.
E        Regex: 'non-finite'
E        Input: '1 validation error for SemanticResult\nvalue\n  Value error, analytics float must be finite [type=value_error, input_value=-inf, input_type=float]\n    For further information visit https://errors.pydantic.dev/2.14/v/value_error'

tests/analytics/test_semantic_result.py:151: AssertionError
_____________ test_non_finite_numeric_values_are_rejected[value3] ______________

value = Decimal('NaN')

    @pytest.mark.parametrize(
        "value",
        [
            float("nan"),
            float("inf"),
            float("-inf"),
            Decimal("NaN"),
            Decimal("Infinity"),
            Decimal("-Infinity"),
        ],
    )
    def test_non_finite_numeric_values_are_rejected(value: float | Decimal) -> None:
        with pytest.raises(ValidationError, match="non-finite"):
>           SemanticResult(
                state=SemanticValueState.VALUE,
                value=value,
                freshness=SemanticFreshness.CURRENT,
                provenance=provenance(),
            )
E           pydantic_core._pydantic_core.ValidationError: 1 validation error for SemanticResult
E           value
E             Value error, analytics decimal must be finite [type=value_error, input_value=Decimal('NaN'), input_type=Decimal]
E               For further information visit https://errors.pydantic.dev/2.14/v/value_error

tests/analytics/test_semantic_result.py:152: ValidationError

During handling of the above exception, another exception occurred:

value = Decimal('NaN')

    @pytest.mark.parametrize(
        "value",
        [
            float("nan"),
            float("inf"),
            float("-inf"),
            Decimal("NaN"),
            Decimal("Infinity"),
            Decimal("-Infinity"),
        ],
    )
    def test_non_finite_numeric_values_are_rejected(value: float | Decimal) -> None:
>       with pytest.raises(ValidationError, match="non-finite"):
E       AssertionError: Regex pattern did not match.
E        Regex: 'non-finite'
E        Input: "1 validation error for SemanticResult\nvalue\n  Value error, analytics decimal must be finite [type=value_error, input_value=Decimal('NaN'), input_type=Decimal]\n    For further information visit https://errors.pydantic.dev/2.14/v/value_error"

tests/analytics/test_semantic_result.py:151: AssertionError
_____________ test_non_finite_numeric_values_are_rejected[value4] ______________

value = Decimal('Infinity')

    @pytest.mark.parametrize(
        "value",
        [
            float("nan"),
            float("inf"),
            float("-inf"),
            Decimal("NaN"),
            Decimal("Infinity"),
            Decimal("-Infinity"),
        ],
    )
    def test_non_finite_numeric_values_are_rejected(value: float | Decimal) -> None:
        with pytest.raises(ValidationError, match="non-finite"):
>           SemanticResult(
                state=SemanticValueState.VALUE,
                value=value,
                freshness=SemanticFreshness.CURRENT,
                provenance=provenance(),
            )
E           pydantic_core._pydantic_core.ValidationError: 1 validation error for SemanticResult
E           value
E             Value error, analytics decimal must be finite [type=value_error, input_value=Decimal('Infinity'), input_type=Decimal]
E               For further information visit https://errors.pydantic.dev/2.14/v/value_error

tests/analytics/test_semantic_result.py:152: ValidationError

During handling of the above exception, another exception occurred:

value = Decimal('Infinity')

    @pytest.mark.parametrize(
        "value",
        [
            float("nan"),
            float("inf"),
            float("-inf"),
            Decimal("NaN"),
            Decimal("Infinity"),
            Decimal("-Infinity"),
        ],
    )
    def test_non_finite_numeric_values_are_rejected(value: float | Decimal) -> None:
>       with pytest.raises(ValidationError, match="non-finite"):
E       AssertionError: Regex pattern did not match.
E        Regex: 'non-finite'
E        Input: "1 validation error for SemanticResult\nvalue\n  Value error, analytics decimal must be finite [type=value_error, input_value=Decimal('Infinity'), input_type=Decimal]\n    For further information visit https://errors.pydantic.dev/2.14/v/value_error"

tests/analytics/test_semantic_result.py:151: AssertionError
_____________ test_non_finite_numeric_values_are_rejected[value5] ______________

value = Decimal('-Infinity')

    @pytest.mark.parametrize(
        "value",
        [
            float("nan"),
            float("inf"),
            float("-inf"),
            Decimal("NaN"),
            Decimal("Infinity"),
            Decimal("-Infinity"),
        ],
    )
    def test_non_finite_numeric_values_are_rejected(value: float | Decimal) -> None:
        with pytest.raises(ValidationError, match="non-finite"):
>           SemanticResult(
                state=SemanticValueState.VALUE,
                value=value,
                freshness=SemanticFreshness.CURRENT,
                provenance=provenance(),
            )
E           pydantic_core._pydantic_core.ValidationError: 1 validation error for SemanticResult
E           value
E             Value error, analytics decimal must be finite [type=value_error, input_value=Decimal('-Infinity'), input_type=Decimal]
E               For further information visit https://errors.pydantic.dev/2.14/v/value_error

tests/analytics/test_semantic_result.py:152: ValidationError

During handling of the above exception, another exception occurred:

value = Decimal('-Infinity')

    @pytest.mark.parametrize(
        "value",
        [
            float("nan"),
            float("inf"),
            float("-inf"),
            Decimal("NaN"),
            Decimal("Infinity"),
            Decimal("-Infinity"),
        ],
    )
    def test_non_finite_numeric_values_are_rejected(value: float | Decimal) -> None:
>       with pytest.raises(ValidationError, match="non-finite"):
E       AssertionError: Regex pattern did not match.
E        Regex: 'non-finite'
E        Input: "1 validation error for SemanticResult\nvalue\n  Value error, analytics decimal must be finite [type=value_error, input_value=Decimal('-Infinity'), input_type=Decimal]\n    For further information visit https://errors.pydantic.dev/2.14/v/value_error"

tests/analytics/test_semantic_result.py:151: AssertionError
__ test_multi_page_sync_commits_atomically_and_only_marks_final_page_current ___

    def test_multi_page_sync_commits_atomically_and_only_marks_final_page_current() -> None:
        source = FakeSource(
            [
                page(after=0, changes=(change(1), change(2)), watermark=3),
                page(after=2, changes=(change(3),), watermark=3, as_of=NOW.replace(minute=1)),
            ]
        )
        sync, storage = coordinator(source)
    
        first = run(sync.run(scope=SCOPE, dataset=DATASET, control=control()))
        assert first.freshness is SyncFreshness.IN_PROGRESS
        assert first.checkpoint is not None
        assert first.checkpoint.last_sequence == 2
        assert first.checkpoint.complete_through_sequence == 0
        assert first.checkpoint.fresh_source_as_of is None
    
        final = run(sync.run(scope=SCOPE, dataset=DATASET, control=control()))
>       assert final.freshness is SyncFreshness.CURRENT
E       AssertionError: assert <SyncFreshness.UNAVAILABLE: 'unavailable'> is <SyncFreshness.CURRENT: 'current'>
E        +  where <SyncFreshness.UNAVAILABLE: 'unavailable'> = SyncOutcome(dataset=AnalyticsDataset(dataset_id='dataset-synthetic', source_id='source-synthetic', source_revision=3, ..._of=None, fresh_committed_at=None), applied_changes=0, issue=<SyncIssue.SOURCE_STALE: 'source_stale'>, duplicate=False).freshness
E        +  and   <SyncFreshness.CURRENT: 'current'> = SyncFreshness.CURRENT

tests/analytics/test_sync.py:235: AssertionError
_ test_lost_commit_acknowledgment_reconciles_checkpoint_before_retrying_changes _

    def test_lost_commit_acknowledgment_reconciles_checkpoint_before_retrying_changes() -> None:
        first_page = page(after=0, changes=(change(1), change(2)), watermark=2)
        second_page = page(after=2, changes=(), watermark=2, as_of=NOW.replace(minute=1))
        source = FakeSource([first_page, second_page])
        storage = MemorySyncStorage()
        storage.fail_after_commit_once = True
        sync, _ = coordinator(source, storage)
    
        uncertain = run(sync.run(scope=SCOPE, dataset=DATASET, control=control()))
        assert uncertain.freshness is SyncFreshness.UNAVAILABLE
        assert uncertain.issue is SyncIssue.DESTINATION_UNAVAILABLE
        assert uncertain.checkpoint is None
        assert len(storage.rows) == 2
    
        recovered = run(sync.run(scope=SCOPE, dataset=DATASET, control=control()))
>       assert recovered.freshness is SyncFreshness.CURRENT
E       AssertionError: assert <SyncFreshness.STALE: 'stale'> is <SyncFreshness.CURRENT: 'current'>
E        +  where <SyncFreshness.STALE: 'stale'> = SyncOutcome(dataset=AnalyticsDataset(dataset_id='dataset-synthetic', source_id='source-synthetic', source_revision=3, ... 0, tzinfo=datetime.timezone.utc)), applied_changes=0, issue=<SyncIssue.SOURCE_STALE: 'source_stale'>, duplicate=False).freshness
E        +  and   <SyncFreshness.CURRENT: 'current'> = SyncFreshness.CURRENT

tests/analytics/test_sync.py:299: AssertionError
_ test_two_phase_sync_publishes_paginated_query_snapshot_without_state_collapse _

    def test_two_phase_sync_publishes_paginated_query_snapshot_without_state_collapse():
        row_a = analytics_row("row-a", "a", special=True)
        row_b = analytics_row("row-b", "b")
        row_c = analytics_row("row-c", "c")
        source = SyntheticChangeSource(
            [
                source_page(after=0, changes=(change(1, row_a), change(2, row_b)), watermark=3),
                source_page(
                    after=2,
                    changes=(change(3, row_c),),
                    watermark=3,
                    as_of=NOW,
                ),
            ]
        )
        destination = AtomicSyntheticDestination()
        authorization = SyntheticAuthorization()
        sync = sync_service(source, destination, authorization)
        queries = query_service(destination, authorization)
    
        first_sync = run(sync.run(scope=TENANT_A, dataset=DATASET, control=control()))
        assert first_sync.freshness is SyncFreshness.IN_PROGRESS
        assert first_sync.checkpoint is not None
        assert first_sync.checkpoint.last_sequence == 2
        assert first_sync.checkpoint.complete_through_sequence == 0
    
        query = AnalyticsQuery(
            dataset=DATASET,
            field_ids=(
                "row-key",
                "metric-zero",
                "metric-null",
                "metric-missing",
                "metric-stale",
                "metric-unavailable",
            ),
>           order_by=(SortField(field_id="row-key", direction="asc"),),
            page_size=2,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_sync_query_acceptance.py:396: ValidationError
___ test_lost_commit_ack_retry_and_idempotent_replay_keep_query_rows_unique ____

    def test_lost_commit_ack_retry_and_idempotent_replay_keep_query_rows_unique():
        stored_row = analytics_row("row-once", "a")
        source = SyntheticChangeSource(
            [
                source_page(after=0, changes=(change(1, stored_row),), watermark=1),
                source_page(after=1, changes=(), watermark=1, as_of=NOW),
            ]
        )
        destination = AtomicSyntheticDestination()
        destination.fail_after_commit_once = True
        authorization = SyntheticAuthorization()
        sync = sync_service(source, destination, authorization)
        queries = query_service(destination, authorization)
    
        lost_ack = run(sync.run(scope=TENANT_A, dataset=DATASET, control=control()))
        assert lost_ack.freshness is SyncFreshness.UNAVAILABLE
        assert lost_ack.issue is SyncIssue.DESTINATION_UNAVAILABLE
        assert lost_ack.checkpoint is None
        assert len(destination.rows[(TENANT_A.tenant_id, DATASET.dataset_id)]) == 1
    
        recovered = run(sync.run(scope=TENANT_A, dataset=DATASET, control=control()))
        assert recovered.freshness is SyncFreshness.CURRENT
        assert recovered.checkpoint is not None
        assert recovered.checkpoint.last_sequence == 1
        assert source.after_sequences == [0, 1]
    
        original_request = destination.commit_requests[0]
        replay = run(
            destination.commit_batch(
                scope=TENANT_A,
                grant=AccessGrant(
                    scope=TENANT_A,
                    dataset=DATASET,
                    actions=frozenset({AccessAction.WRITE_ANALYTICAL}),
                    grant_id="synthetic-replay-grant",
                    authorization_revision=4,
                ),
                request=original_request,
                control=control(),
            )
        )
        assert replay.duplicate is True
        assert replay.applied_changes == 0
        assert destination.applied_row_changes == 1
    
        query = AnalyticsQuery(
            dataset=DATASET,
            field_ids=("row-key", "metric-zero"),
>           order_by=(SortField(field_id="row-key", direction="asc"),),
            page_size=2,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_sync_query_acceptance.py:502: ValidationError
__ test_cancelled_source_read_preserves_checkpoint_and_retry_reuses_position ___

    def test_cancelled_source_read_preserves_checkpoint_and_retry_reuses_position():
        initial_row = analytics_row("row-before", "a")
        next_row = analytics_row("row-after", "b")
        destination = AtomicSyntheticDestination()
        authorization = SyntheticAuthorization()
        seed_source = SyntheticChangeSource(
            [source_page(after=0, changes=(change(1, initial_row),), watermark=1)]
        )
        sync = sync_service(seed_source, destination, authorization)
        seed = run(sync.run(scope=TENANT_A, dataset=DATASET, control=control()))
        assert seed.freshness is SyncFreshness.CURRENT
        committed_checkpoint = destination.checkpoints[(TENANT_A.tenant_id, DATASET.dataset_id)]
    
        blocked_source = SyntheticChangeSource(
            [source_page(after=1, changes=(change(2, next_row),), watermark=2)],
            block_first_read=True,
        )
        interrupted_sync = sync_service(blocked_source, destination, authorization)
    
        async def interrupt_and_retry():
            interrupted = asyncio.create_task(
                interrupted_sync.run(scope=TENANT_A, dataset=DATASET, control=control())
            )
            await blocked_source.read_started.wait()
            interrupted.cancel()
            with pytest.raises(asyncio.CancelledError):
                await interrupted
    
            assert destination.checkpoints[(TENANT_A.tenant_id, DATASET.dataset_id)] == committed_checkpoint
            assert blocked_source.after_sequences == [1]
            assert destination.commit_requests[-1].next_sequence == 1
    
            retry = await interrupted_sync.run(scope=TENANT_A, dataset=DATASET, control=control())
            assert retry.freshness is SyncFreshness.CURRENT
            assert retry.checkpoint is not None
            assert retry.checkpoint.last_sequence == 2
    
        run(interrupt_and_retry())
        assert blocked_source.after_sequences == [1, 1]
    
        query = AnalyticsQuery(
            dataset=DATASET,
            field_ids=("row-key", "metric-zero"),
>           order_by=(SortField(field_id="row-key", direction="asc"),),
            page_size=2,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_sync_query_acceptance.py:553: ValidationError
____ test_cross_tenant_query_denial_never_dispatches_to_shared_destination _____

    def test_cross_tenant_query_denial_never_dispatches_to_shared_destination():
        row_a = analytics_row("tenant-a-row", "a")
        source = SyntheticChangeSource(
            [source_page(after=0, changes=(change(1, row_a),), watermark=1)]
        )
        destination = AtomicSyntheticDestination()
        sync_authorization = SyntheticAuthorization()
        sync = sync_service(source, destination, sync_authorization)
        seeded = run(sync.run(scope=TENANT_A, dataset=DATASET, control=control()))
        assert seeded.freshness is SyncFreshness.CURRENT
    
        deny_tenant_b = SyntheticAuthorization(denied_scopes=frozenset({TENANT_B}))
        queries = query_service(destination, deny_tenant_b)
        query = AnalyticsQuery(
            dataset=DATASET,
            field_ids=("row-key", "metric-zero"),
>           order_by=(SortField(field_id="row-key", direction="asc"),),
            page_size=2,
        )
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for SortField
E       direction
E         Input should be an instance of OrderDirection [type=is_instance_of, input_value='asc', input_type=str]
E           For further information visit https://errors.pydantic.dev/2.14/v/is_instance_of

tests/analytics/test_sync_query_acceptance.py:583: ValidationError
_ test_versioned_layout_round_trips_stable_kpi_references_without_query_payloads _

    def test_versioned_layout_round_trips_stable_kpi_references_without_query_payloads():
        document = layout()
    
        encoded = document.model_dump(mode="json")
    
        assert encoded["schema_version"] == 1
        assert encoded["tiles"][0]["kpi_id"] == "kpi.revenue"
        assert encoded["tiles"][0]["kpi_version"] == 3
        assert "tenant_id" not in encoded
        assert "sql" not in encoded
>       assert DashboardLayout.model_validate(encoded) == document
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for DashboardLayout
E       tiles
E         Input should be a valid tuple [type=tuple_type, input_value=[{'tile_id': 'tile.revenu...an': 6, 'row_span': 2}}], input_type=list]
E           For further information visit https://errors.pydantic.dev/2.14/v/tuple_type

tests/dashboard/test_layout_contract.py:127: ValidationError
______ test_layout_rejects_tile_positions_beyond_the_bounded_grid_height _______

    def test_layout_rejects_tile_positions_beyond_the_bounded_grid_height():
>       with pytest.raises(ValidationError):
E       Failed: DID NOT RAISE <class 'pydantic_core._pydantic_core.ValidationError'>

tests/dashboard/test_layout_contract.py:187: Failed
____ test_json_export_boundary_emits_tagged_decimal_without_float_coercion _____

    def test_json_export_boundary_emits_tagged_decimal_without_float_coercion():
        table = TableWidgetView(
            widget_id="tile.export",
            kpi_id="kpi.amount",
            kpi_version=3,
            label_key="kpi.amount",
            dataset_id="dataset.synthetic",
            source_id="source.synthetic",
            dataset_revision=11,
            source_revision=4,
            status=AnalyticsQueryStatus.COMPLETE,
            issues=(),
            as_of=AS_OF,
            next_cursor=None,
            columns=(TableColumn(field_id="field.amount", label_key="measure.amount"),),
            rows=(
                TableRow(
                    row_id="row.synthetic",
                    cells=(AnalyticsCell(state=AnalyticsValueState.VALUE, value=EXACT_DECIMAL),),
                ),
            ),
        )
>       service = DashboardExportService(
            dashboards=DashboardService(
                authorization=DashboardAuthorization(),
                operations=DashboardOperations(),
            ),
            policy=ExportPolicy(),
        )
E       TypeError: DashboardExportService.__init__() missing 1 required keyword-only argument: 'visualizations'

tests/dashboard/test_scalar_precision.py:374: TypeError
=============================== warnings summary ===============================
tests/dashboard/test_interaction_result_validation.py:417
  /tmp/dashboard-w08-worker2/tests/dashboard/test_interaction_result_validation.py:417: PytestUnknownMarkWarning: Unknown pytest.mark.asyncio - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
    @pytest.mark.asyncio

tests/dashboard/test_interaction_result_validation.py:440
  /tmp/dashboard-w08-worker2/tests/dashboard/test_interaction_result_validation.py:440: PytestUnknownMarkWarning: Unknown pytest.mark.asyncio - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
    @pytest.mark.asyncio

tests/dashboard/test_interactions.py:307
  /tmp/dashboard-w08-worker2/tests/dashboard/test_interactions.py:307: PytestUnknownMarkWarning: Unknown pytest.mark.asyncio - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
    @pytest.mark.asyncio

tests/dashboard/test_interactions.py:339
  /tmp/dashboard-w08-worker2/tests/dashboard/test_interactions.py:339: PytestUnknownMarkWarning: Unknown pytest.mark.asyncio - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
    @pytest.mark.asyncio

tests/dashboard/test_interactions.py:357
  /tmp/dashboard-w08-worker2/tests/dashboard/test_interactions.py:357: PytestUnknownMarkWarning: Unknown pytest.mark.asyncio - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
    @pytest.mark.asyncio

tests/dashboard/test_interactions.py:374
  /tmp/dashboard-w08-worker2/tests/dashboard/test_interactions.py:374: PytestUnknownMarkWarning: Unknown pytest.mark.asyncio - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
    @pytest.mark.asyncio

tests/dashboard/test_interactions.py:389
  /tmp/dashboard-w08-worker2/tests/dashboard/test_interactions.py:389: PytestUnknownMarkWarning: Unknown pytest.mark.asyncio - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
    @pytest.mark.asyncio

tests/dashboard/test_interactions.py:433
  /tmp/dashboard-w08-worker2/tests/dashboard/test_interactions.py:433: PytestUnknownMarkWarning: Unknown pytest.mark.asyncio - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
    @pytest.mark.asyncio

tests/analytics/test_sync_receipts.py::test_forged_or_malformed_receipts_are_total_false[wrong-nested-type]
  /tmp/dashboard-w08-worker2/.venv/lib/python3.12/site-packages/pydantic/main.py:520: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `SyncCheckpoint` - serialized value may not be as expected [field_name='checkpoint', input_value={'not': 'a checkpoint'}, input_type=dict])
    return self.__pydantic_serializer__.to_python(

tests/analytics/test_sync_receipts.py::test_forged_or_malformed_receipts_are_total_false[malformed-model-construct]
  /tmp/dashboard-w08-worker2/.venv/lib/python3.12/site-packages/pydantic/main.py:520: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `datetime` - serialized value may not be as expected [field_name='observed_source_as_of', input_value='not-a-datetime', input_type=str])
    return self.__pydantic_serializer__.to_python(

tests/analytics/test_sync_receipts.py::test_malformed_nested_receipt_flows_to_invalid_receipt_outcome
  /tmp/dashboard-w08-worker2/.venv/lib/python3.12/site-packages/pydantic/main.py:520: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `SyncCheckpoint` - serialized value may not be as expected [field_name='checkpoint', input_value={'forged': True}, input_type=dict])
    return self.__pydantic_serializer__.to_python(

tests/dashboard/test_interaction_result_validation.py::test_current_grant_is_resolved_after_semantics_and_passed_to_dispatch
tests/dashboard/test_interaction_result_validation.py::test_query_authorization_denial_prevents_dispatch
tests/dashboard/test_interactions.py::test_interaction_maps_typed_filters_drilldown_and_keeps_revision_page_binding
tests/dashboard/test_interactions.py::test_stale_dashboard_revision_stops_before_semantics_or_query_dispatch
tests/dashboard/test_interactions.py::test_denied_dashboard_read_stops_before_semantics_or_dispatch
tests/dashboard/test_interactions.py::test_changed_semantic_revision_stops_before_dispatch
tests/dashboard/test_interactions.py::test_unknown_filter_or_drill_dimension_fails_closed_before_dispatch
tests/dashboard/test_interactions.py::test_server_limits_and_cancellation_stop_dispatch_and_oversized_result_is_not_truncated
  /tmp/dashboard-w08-worker2/.venv/lib/python3.12/site-packages/_pytest/python.py:148: PytestUnhandledCoroutineWarning: async def functions are not natively supported and have been skipped.
  You need to install a suitable plugin for your async framework, for example:
    - anyio
    - pytest-asyncio
    - pytest-tornasync
    - pytest-trio
    - pytest-twisted
    warnings.warn(PytestUnhandledCoroutineWarning(msg.format(nodeid)))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
---- generated xml file: /workspace/work/w08-evidence/worker2-remaining.xml ----
=========================== short test summary info ============================
SKIPPED [8] .venv/lib/python3.12/site-packages/_pytest/python.py:149: async def function and no async plugin installed (see warnings)
FAILED tests/analytics/test_contracts.py::test_grant_is_bound_to_tenant_exact_dataset_revision_and_action
FAILED tests/analytics/test_contracts.py::test_structured_query_rejects_unbounded_or_non_identifier_inputs
FAILED tests/analytics/test_kpi.py::test_json_filter_uses_declared_scalar_type[text-2026-01-01-2026-01-01-str]
FAILED tests/analytics/test_query_execution.py::test_query_returns_explicit_page_and_signed_context_bound_continuation
FAILED tests/analytics/test_query_execution.py::test_authorization_denial_does_not_dispatch_query
FAILED tests/analytics/test_query_execution.py::test_revocation_during_execution_prevents_returning_fetched_rows
FAILED tests/analytics/test_query_execution.py::test_cursor_replay_or_context_mismatch_fails_before_storage[tamper]
FAILED tests/analytics/test_query_execution.py::test_cursor_replay_or_context_mismatch_fails_before_storage[query]
FAILED tests/analytics/test_query_execution.py::test_cursor_replay_or_context_mismatch_fails_before_storage[page_size]
FAILED tests/analytics/test_query_execution.py::test_cursor_replay_or_context_mismatch_fails_before_storage[tenant]
FAILED tests/analytics/test_query_execution.py::test_expired_cursor_is_rejected_after_fresh_authorization
FAILED tests/analytics/test_query_execution.py::test_authorization_revision_change_invalidates_existing_cursor
FAILED tests/analytics/test_query_execution.py::test_provider_cannot_return_wrong_dataset_or_exceed_row_page_bounds
FAILED tests/analytics/test_query_execution.py::test_cumulative_row_cap_fails_explicitly_instead_of_dropping_continuation
FAILED tests/analytics/test_query_execution.py::test_continuation_must_advance_and_include_progress[rows0]
FAILED tests/analytics/test_query_execution.py::test_continuation_must_advance_and_include_progress[rows1]
FAILED tests/analytics/test_query_execution.py::test_final_signed_cursor_bytes_are_counted_against_response_limit
FAILED tests/analytics/test_query_execution.py::test_stale_partial_and_unavailable_states_are_preserved
FAILED tests/analytics/test_query_execution.py::test_timeout_cancels_storage_and_returns_stable_deadline_error
FAILED tests/analytics/test_query_execution.py::test_nonsettling_executor_is_fenced_and_holds_its_slot_until_settlement
FAILED tests/analytics/test_query_execution.py::test_caller_cancellation_of_nonsettling_executor_returns_promptly_and_keeps_slot
FAILED tests/analytics/test_query_execution.py::test_authorization_timeout_fails_closed_without_query_dispatch
FAILED tests/analytics/test_query_execution.py::test_caller_cancellation_cancels_storage_and_never_returns_partial_success
FAILED tests/analytics/test_query_execution.py::test_operation_cancellation_signal_cancels_storage
FAILED tests/analytics/test_query_execution.py::test_concurrency_limits_reject_without_queue_and_release_slots[1-2-4-source-other]
FAILED tests/analytics/test_query_execution.py::test_concurrency_limits_reject_without_queue_and_release_slots[2-1-4-source-synthetic]
FAILED tests/analytics/test_query_execution.py::test_concurrency_limits_reject_without_queue_and_release_slots[2-2-1-source-other]
FAILED tests/analytics/test_query_execution.py::test_source_admission_key_is_tenant_scoped_when_source_ids_collide
FAILED tests/analytics/test_query_execution.py::test_executor_exception_is_sanitized_from_public_error
FAILED tests/analytics/test_query_execution.py::test_forged_operation_limits_fail_closed_before_authorization
FAILED tests/analytics/test_semantic_result.py::test_non_finite_numeric_values_are_rejected[nan]
FAILED tests/analytics/test_semantic_result.py::test_non_finite_numeric_values_are_rejected[inf]
FAILED tests/analytics/test_semantic_result.py::test_non_finite_numeric_values_are_rejected[-inf]
FAILED tests/analytics/test_semantic_result.py::test_non_finite_numeric_values_are_rejected[value3]
FAILED tests/analytics/test_semantic_result.py::test_non_finite_numeric_values_are_rejected[value4]
FAILED tests/analytics/test_semantic_result.py::test_non_finite_numeric_values_are_rejected[value5]
FAILED tests/analytics/test_sync.py::test_multi_page_sync_commits_atomically_and_only_marks_final_page_current
FAILED tests/analytics/test_sync.py::test_lost_commit_acknowledgment_reconciles_checkpoint_before_retrying_changes
FAILED tests/analytics/test_sync_query_acceptance.py::test_two_phase_sync_publishes_paginated_query_snapshot_without_state_collapse
FAILED tests/analytics/test_sync_query_acceptance.py::test_lost_commit_ack_retry_and_idempotent_replay_keep_query_rows_unique
FAILED tests/analytics/test_sync_query_acceptance.py::test_cancelled_source_read_preserves_checkpoint_and_retry_reuses_position
FAILED tests/analytics/test_sync_query_acceptance.py::test_cross_tenant_query_denial_never_dispatches_to_shared_destination
FAILED tests/dashboard/test_layout_contract.py::test_versioned_layout_round_trips_stable_kpi_references_without_query_payloads
FAILED tests/dashboard/test_layout_contract.py::test_layout_rejects_tile_positions_beyond_the_bounded_grid_height
FAILED tests/dashboard/test_scalar_precision.py::test_json_export_boundary_emits_tagged_decimal_without_float_coercion
45 failed, 204 passed, 8 skipped, 19 warnings in 2.57s
end_utc=2026-12-06T17:46:39Z
pytest_exit_code=123
~~~~

## `worker3.log`

~~~~text
suite=Flutter/UI/localization/visualization/client integration
revision=a105264fa7ecf78b91924e8a1b5f737e63eba58b
branch=integration/w08-final-readiness (detached checkout)
status_begin
## HEAD (no branch)
?? ../../pub-cache/
?? ../../xdg-config/
status_end
flutter_version_begin
Flutter 3.50.2 • channel stable • https://github.com/flutter/flutter.git
Framework • revision 7ba05ddf9b (2 days ago) • 2026-12-04 15:16:04 -0800
Engine • hash 30b324ad2b91dcbebcffcb12b29235730e06170e (revision 243fd89367) (4 days ago) • 2026-12-02 22:13:26.000Z
Tools • Dart 3.14.2 • DevTools 2.61.0
flutter_version_end
requested_branch=integration/w08-final-readiness
checkout_state=detached at exact authorized revision
lockfile_sha256=f089c36d48b748252289c9594e183c826c56592723ec942ca93d3e9a0f0585c4
locked_dependencies_begin
async=2.13.1
boolean_selector=2.1.2
characters=1.4.1
clock=1.1.3
collection=1.19.1
fake_async=1.3.3
flutter=0.0.0
flutter_localizations=0.0.0
flutter_test=0.0.0
intl=0.20.3
leak_tracker=11.0.2
leak_tracker_flutter_testing=3.0.10
leak_tracker_testing=3.0.2
listen=1.0.1
matcher=0.12.20
material_color_utilities=0.13.0
meta=1.19.0
path=1.9.1
sky_engine=0.0.0
source_span=1.10.2
stack_trace=1.12.2
stream_channel=2.1.4
string_scanner=1.4.1
term_glyph=1.2.2
test_api=0.7.14
vector_math=2.4.4
vm_service=15.4.0
locked_dependencies_end
command=XDG_CONFIG_HOME=/workspace/work/worker3/xdg-config FLUTTER_SUPPRESS_ANALYTICS=true PUB_CACHE=/workspace/work/worker3/pub-cache PATH=/workspace/flutter-sdk-3.50.2/bin:$PATH flutter test --machine test
start_utc=2026-12-06T17:44:44+00:00
duration_seconds=61
exit_code=1
end_utc=2026-12-06T17:45:45+00:00
Resolving dependencies...
Downloading packages...
  material_color_utilities 0.13.0 (0.13.1 available)
  test_api 0.7.14 (0.7.15 available)
Got dependencies!
2 packages have newer versions incompatible with dependency constraints.
Try `flutter pub outdated` for more information.
{"protocolVersion":"0.1.1","runnerVersion":null,"pid":2737,"type":"start","time":0}
{"suite":{"id":0,"platform":"vm","path":"/workspace/work/worker3/apps/dashboard/test/l10n/dashboard_localization_test.dart"},"type":"suite","time":0}
{"test":{"id":1,"name":"loading /workspace/work/worker3/apps/dashboard/test/l10n/dashboard_localization_test.dart","suiteID":0,"groupIDs":[],"metadata":{"skip":false,"skipReason":null},"line":null,"column":null,"url":null},"type":"testStart","time":2}
{"count":10,"time":9,"type":"allSuites"}
lib/dashboard_app.dart:84:63: Error: Constant expression expected.
Try inserting 'const'.
          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(
                                                              ^^^^^^^^^^^^
lib/dashboard_app.dart:49:31: Error: The getter 'sessionPolicy' isn't defined for the type 'DashboardScreenGateway'.
 - 'DashboardScreenGateway' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').
Try correcting the name to the name of an existing getter, or defining a getter or field named 'sessionPolicy'.
        !identical(configured.sessionPolicy, policy)) {
                              ^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:315:31: Error: Property 'dashboardRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
            (exportProvenance.dashboardRevision != layout.revision ||
                              ^^^^^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:317:38: Error: Property 'kpiId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                    exportProvenance.kpiId == item.kpiId &&
                                     ^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:318:38: Error: Property 'kpiVersion' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                    exportProvenance.kpiVersion == item.kpiVersion) ||
                                     ^^^^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:319:34: Error: Property 'modelId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                exportProvenance.modelId != semanticModelId ||
                                 ^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:320:34: Error: Property 'modelRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                exportProvenance.modelRevision != semanticModelRevision))) {
                                 ^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:565:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.
Try using a constructor or factory that is 'const'.
            DashboardVisualizationCell(state: VisualizationValueState.missing),
            ^^^^^^^^^^^^^^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:566:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.
Try using a constructor or factory that is 'const'.
            DashboardVisualizationCell(state: VisualizationValueState.unavailable),
            ^^^^^^^^^^^^^^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:740:55: Error: The getter 'resolver' isn't defined for the type '_ProductDashboardPageState'.
 - '_ProductDashboardPageState' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').
Try correcting the name to the name of an existing getter, or defining a getter or field named 'resolver'.
                            _formatScalar(formatters, resolver),
                                                      ^^^^^^^^
lib/dashboard_app.dart:84:63: Error: Constant evaluation error:
          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(
                                                              ^
lib/dashboard_app.dart:85:22: Context: The variable 'gateway' is not a constant, only constant expressions are allowed.
            gateway: gateway,
                     ^
{"testID":1,"error":"Failed to load \"/workspace/work/worker3/apps/dashboard/test/l10n/dashboard_localization_test.dart\":\nCompilation failed for testPath=/workspace/work/worker3/apps/dashboard/test/l10n/dashboard_localization_test.dart: lib/dashboard_app.dart:84:63: Error: Constant expression expected.\nTry inserting 'const'.\n          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(\n                                                              ^^^^^^^^^^^^\nlib/dashboard_app.dart:49:31: Error: The getter 'sessionPolicy' isn't defined for the type 'DashboardScreenGateway'.\n - 'DashboardScreenGateway' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').\nTry correcting the name to the name of an existing getter, or defining a getter or field named 'sessionPolicy'.\n        !identical(configured.sessionPolicy, policy)) {\n                              ^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:315:31: Error: Property 'dashboardRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n            (exportProvenance.dashboardRevision != layout.revision ||\n                              ^^^^^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:317:38: Error: Property 'kpiId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                    exportProvenance.kpiId == item.kpiId &&\n                                     ^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:318:38: Error: Property 'kpiVersion' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                    exportProvenance.kpiVersion == item.kpiVersion) ||\n                                     ^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:319:34: Error: Property 'modelId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                exportProvenance.modelId != semanticModelId ||\n                                 ^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:320:34: Error: Property 'modelRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                exportProvenance.modelRevision != semanticModelRevision))) {\n                                 ^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:565:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.\nTry using a constructor or factory that is 'const'.\n            DashboardVisualizationCell(state: VisualizationValueState.missing),\n            ^^^^^^^^^^^^^^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:566:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.\nTry using a constructor or factory that is 'const'.\n            DashboardVisualizationCell(state: VisualizationValueState.unavailable),\n            ^^^^^^^^^^^^^^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:740:55: Error: The getter 'resolver' isn't defined for the type '_ProductDashboardPageState'.\n - '_ProductDashboardPageState' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').\nTry correcting the name to the name of an existing getter, or defining a getter or field named 'resolver'.\n                            _formatScalar(formatters, resolver),\n                                                      ^^^^^^^^\nlib/dashboard_app.dart:84:63: Error: Constant evaluation error:\n          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(\n                                                              ^\nlib/dashboard_app.dart:85:22: Context: The variable 'gateway' is not a constant, only constant expressions are allowed.\n            gateway: gateway,\n                     ^\n.","stackTrace":"","isFailure":false,"type":"error","time":10633}
{"testID":1,"result":"error","skipped":false,"hidden":false,"type":"testDone","time":10639}
{"suite":{"id":2,"platform":"vm","path":"/workspace/work/worker3/apps/dashboard/test/dashboard_app_configuration_regression_test.dart"},"type":"suite","time":10641}
{"test":{"id":3,"name":"loading /workspace/work/worker3/apps/dashboard/test/dashboard_app_configuration_regression_test.dart","suiteID":2,"groupIDs":[],"metadata":{"skip":false,"skipReason":null},"line":null,"column":null,"url":null},"type":"testStart","time":10641}
{"testID":1,"error":"Error: The Dart compiler exited unexpectedly.","stackTrace":"package:flutter_tools/src/base/common.dart 36:3  throwToolExit\npackage:flutter_tools/src/compile.dart 1029:11   DefaultResidentCompiler._compile.<fn>\ndart:async/future_impl.dart 961:45               Future._propagateToListeners.handleValueCallback\ndart:async/future_impl.dart 990:13               Future._propagateToListeners\ndart:async/future_impl.dart 874:9                Future._propagateToListeners\ndart:async/future_impl.dart 732:5                Future._completeWithValue\ndart:async/future_impl.dart 816:7                Future._asyncCompleteWithValue.<fn>\ndart:async/zone.dart 474:14                      Zone.runGuarded\ndart:async/zone.dart 604:18                      Zone.bindCallbackGuarded.<fn>\ndart:async/schedule_microtask.dart 40:35         _microtaskLoop\ndart:async/schedule_microtask.dart 49:5          _startMicrotaskLoop\ndart:isolate-patch/isolate_patch.dart 127:13     _runPendingImmediateCallback\ndart:isolate-patch/isolate_patch.dart 193:5      _RawReceivePort._handleMessage\n","isFailure":false,"type":"error","time":10657}
lib/dashboard_app.dart:84:63: Error: Constant expression expected.
Try inserting 'const'.
          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(
                                                              ^^^^^^^^^^^^
lib/dashboard_app.dart:49:31: Error: The getter 'sessionPolicy' isn't defined for the type 'DashboardScreenGateway'.
 - 'DashboardScreenGateway' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').
Try correcting the name to the name of an existing getter, or defining a getter or field named 'sessionPolicy'.
        !identical(configured.sessionPolicy, policy)) {
                              ^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:315:31: Error: Property 'dashboardRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
            (exportProvenance.dashboardRevision != layout.revision ||
                              ^^^^^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:317:38: Error: Property 'kpiId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                    exportProvenance.kpiId == item.kpiId &&
                                     ^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:318:38: Error: Property 'kpiVersion' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                    exportProvenance.kpiVersion == item.kpiVersion) ||
                                     ^^^^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:319:34: Error: Property 'modelId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                exportProvenance.modelId != semanticModelId ||
                                 ^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:320:34: Error: Property 'modelRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                exportProvenance.modelRevision != semanticModelRevision))) {
                                 ^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:565:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.
Try using a constructor or factory that is 'const'.
            DashboardVisualizationCell(state: VisualizationValueState.missing),
            ^^^^^^^^^^^^^^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:566:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.
Try using a constructor or factory that is 'const'.
            DashboardVisualizationCell(state: VisualizationValueState.unavailable),
            ^^^^^^^^^^^^^^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:740:55: Error: The getter 'resolver' isn't defined for the type '_ProductDashboardPageState'.
 - '_ProductDashboardPageState' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').
Try correcting the name to the name of an existing getter, or defining a getter or field named 'resolver'.
                            _formatScalar(formatters, resolver),
                                                      ^^^^^^^^
lib/dashboard_app.dart:84:63: Error: Constant evaluation error:
          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(
                                                              ^
lib/dashboard_app.dart:85:22: Context: The variable 'gateway' is not a constant, only constant expressions are allowed.
            gateway: gateway,
                     ^
{"testID":3,"error":"Failed to load \"/workspace/work/worker3/apps/dashboard/test/dashboard_app_configuration_regression_test.dart\":\nCompilation failed for testPath=/workspace/work/worker3/apps/dashboard/test/dashboard_app_configuration_regression_test.dart: lib/dashboard_app.dart:84:63: Error: Constant expression expected.\nTry inserting 'const'.\n          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(\n                                                              ^^^^^^^^^^^^\nlib/dashboard_app.dart:49:31: Error: The getter 'sessionPolicy' isn't defined for the type 'DashboardScreenGateway'.\n - 'DashboardScreenGateway' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').\nTry correcting the name to the name of an existing getter, or defining a getter or field named 'sessionPolicy'.\n        !identical(configured.sessionPolicy, policy)) {\n                              ^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:315:31: Error: Property 'dashboardRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n            (exportProvenance.dashboardRevision != layout.revision ||\n                              ^^^^^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:317:38: Error: Property 'kpiId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                    exportProvenance.kpiId == item.kpiId &&\n                                     ^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:318:38: Error: Property 'kpiVersion' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                    exportProvenance.kpiVersion == item.kpiVersion) ||\n                                     ^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:319:34: Error: Property 'modelId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                exportProvenance.modelId != semanticModelId ||\n                                 ^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:320:34: Error: Property 'modelRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                exportProvenance.modelRevision != semanticModelRevision))) {\n                                 ^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:565:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.\nTry using a constructor or factory that is 'const'.\n            DashboardVisualizationCell(state: VisualizationValueState.missing),\n            ^^^^^^^^^^^^^^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:566:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.\nTry using a constructor or factory that is 'const'.\n            DashboardVisualizationCell(state: VisualizationValueState.unavailable),\n            ^^^^^^^^^^^^^^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:740:55: Error: The getter 'resolver' isn't defined for the type '_ProductDashboardPageState'.\n - '_ProductDashboardPageState' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').\nTry correcting the name to the name of an existing getter, or defining a getter or field named 'resolver'.\n                            _formatScalar(formatters, resolver),\n                                                      ^^^^^^^^\nlib/dashboard_app.dart:84:63: Error: Constant evaluation error:\n          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(\n                                                              ^\nlib/dashboard_app.dart:85:22: Context: The variable 'gateway' is not a constant, only constant expressions are allowed.\n            gateway: gateway,\n                     ^\n.","stackTrace":"","isFailure":false,"type":"error","time":19299}
{"testID":3,"result":"error","skipped":false,"hidden":false,"type":"testDone","time":19299}
{"suite":{"id":4,"platform":"vm","path":"/workspace/work/worker3/apps/dashboard/test/widget/dashboard_accessibility_test.dart"},"type":"suite","time":19300}
{"test":{"id":5,"name":"loading /workspace/work/worker3/apps/dashboard/test/widget/dashboard_accessibility_test.dart","suiteID":4,"groupIDs":[],"metadata":{"skip":false,"skipReason":null},"line":null,"column":null,"url":null},"type":"testStart","time":19300}
{"testID":1,"error":"Error: The Dart compiler exited unexpectedly.","stackTrace":"package:flutter_tools/src/base/common.dart 36:3  throwToolExit\npackage:flutter_tools/src/compile.dart 1029:11   DefaultResidentCompiler._compile.<fn>\ndart:async/future_impl.dart 961:45               Future._propagateToListeners.handleValueCallback\ndart:async/future_impl.dart 990:13               Future._propagateToListeners\ndart:async/future_impl.dart 874:9                Future._propagateToListeners\ndart:async/future_impl.dart 732:5                Future._completeWithValue\ndart:async/future_impl.dart 816:7                Future._asyncCompleteWithValue.<fn>\ndart:async/zone.dart 474:14                      Zone.runGuarded\ndart:async/zone.dart 604:18                      Zone.bindCallbackGuarded.<fn>\ndart:async/schedule_microtask.dart 40:35         _microtaskLoop\ndart:async/schedule_microtask.dart 49:5          _startMicrotaskLoop\ndart:isolate-patch/isolate_patch.dart 127:13     _runPendingImmediateCallback\ndart:isolate-patch/isolate_patch.dart 193:5      _RawReceivePort._handleMessage\n","isFailure":false,"type":"error","time":19322}
test/widget/dashboard_accessibility_test.dart:54:32: Error: Undefined name 'SemanticsFlag'.
      expect(semantics.hasFlag(SemanticsFlag.isFocusable), isTrue);
                               ^^^^^^^^^^^^^
test/widget/dashboard_accessibility_test.dart:55:32: Error: Undefined name 'SemanticsFlag'.
      expect(semantics.hasFlag(SemanticsFlag.isLiveRegion), isTrue);
                               ^^^^^^^^^^^^^
test/widget/dashboard_accessibility_test.dart:66:45: Error: Undefined name 'SemanticsFlag'.
        tester.getSemantics(region).hasFlag(SemanticsFlag.isFocused),
                                            ^^^^^^^^^^^^^
test/widget/dashboard_accessibility_test.dart:129:48: Error: Undefined name 'SemanticsFlag'.
    expect(tester.getSemantics(region).hasFlag(SemanticsFlag.isLiveRegion), isTrue);
                                               ^^^^^^^^^^^^^
test/widget/dashboard_accessibility_test.dart:182:33: Error: Undefined name 'SemanticsFlag'.
    expect(columnHeader.hasFlag(SemanticsFlag.isHeader), isTrue);
                                ^^^^^^^^^^^^^
{"testID":5,"error":"Failed to load \"/workspace/work/worker3/apps/dashboard/test/widget/dashboard_accessibility_test.dart\":\nCompilation failed for testPath=/workspace/work/worker3/apps/dashboard/test/widget/dashboard_accessibility_test.dart: test/widget/dashboard_accessibility_test.dart:54:32: Error: Undefined name 'SemanticsFlag'.\n      expect(semantics.hasFlag(SemanticsFlag.isFocusable), isTrue);\n                               ^^^^^^^^^^^^^\ntest/widget/dashboard_accessibility_test.dart:55:32: Error: Undefined name 'SemanticsFlag'.\n      expect(semantics.hasFlag(SemanticsFlag.isLiveRegion), isTrue);\n                               ^^^^^^^^^^^^^\ntest/widget/dashboard_accessibility_test.dart:66:45: Error: Undefined name 'SemanticsFlag'.\n        tester.getSemantics(region).hasFlag(SemanticsFlag.isFocused),\n                                            ^^^^^^^^^^^^^\ntest/widget/dashboard_accessibility_test.dart:129:48: Error: Undefined name 'SemanticsFlag'.\n    expect(tester.getSemantics(region).hasFlag(SemanticsFlag.isLiveRegion), isTrue);\n                                               ^^^^^^^^^^^^^\ntest/widget/dashboard_accessibility_test.dart:182:33: Error: Undefined name 'SemanticsFlag'.\n    expect(columnHeader.hasFlag(SemanticsFlag.isHeader), isTrue);\n                                ^^^^^^^^^^^^^\n.","stackTrace":"","isFailure":false,"type":"error","time":26756}
{"testID":5,"result":"error","skipped":false,"hidden":false,"type":"testDone","time":26757}
{"suite":{"id":6,"platform":"vm","path":"/workspace/work/worker3/apps/dashboard/test/widget/product_dashboard_page_test.dart"},"type":"suite","time":26757}
{"test":{"id":7,"name":"loading /workspace/work/worker3/apps/dashboard/test/widget/product_dashboard_page_test.dart","suiteID":6,"groupIDs":[],"metadata":{"skip":false,"skipReason":null},"line":null,"column":null,"url":null},"type":"testStart","time":26757}
{"testID":1,"error":"Error: The Dart compiler exited unexpectedly.","stackTrace":"package:flutter_tools/src/base/common.dart 36:3  throwToolExit\npackage:flutter_tools/src/compile.dart 1029:11   DefaultResidentCompiler._compile.<fn>\ndart:async/future_impl.dart 961:45               Future._propagateToListeners.handleValueCallback\ndart:async/future_impl.dart 990:13               Future._propagateToListeners\ndart:async/future_impl.dart 874:9                Future._propagateToListeners\ndart:async/future_impl.dart 732:5                Future._completeWithValue\ndart:async/future_impl.dart 816:7                Future._asyncCompleteWithValue.<fn>\ndart:async/zone.dart 474:14                      Zone.runGuarded\ndart:async/zone.dart 604:18                      Zone.bindCallbackGuarded.<fn>\ndart:async/schedule_microtask.dart 40:35         _microtaskLoop\ndart:async/schedule_microtask.dart 49:5          _startMicrotaskLoop\ndart:isolate-patch/isolate_patch.dart 127:13     _runPendingImmediateCallback\ndart:isolate-patch/isolate_patch.dart 193:5      _RawReceivePort._handleMessage\n","isFailure":false,"type":"error","time":26778}
lib/dashboard_app.dart:84:63: Error: Constant expression expected.
Try inserting 'const'.
          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(
                                                              ^^^^^^^^^^^^
test/widget/product_dashboard_page_test.dart:140:31: Error: Undefined name 'LogicalKeyboardKey'.
    await tester.sendKeyEvent(LogicalKeyboardKey.tab);
                              ^^^^^^^^^^^^^^^^^^
lib/dashboard_app.dart:49:31: Error: The getter 'sessionPolicy' isn't defined for the type 'DashboardScreenGateway'.
 - 'DashboardScreenGateway' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').
Try correcting the name to the name of an existing getter, or defining a getter or field named 'sessionPolicy'.
        !identical(configured.sessionPolicy, policy)) {
                              ^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:315:31: Error: Property 'dashboardRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
            (exportProvenance.dashboardRevision != layout.revision ||
                              ^^^^^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:317:38: Error: Property 'kpiId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                    exportProvenance.kpiId == item.kpiId &&
                                     ^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:318:38: Error: Property 'kpiVersion' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                    exportProvenance.kpiVersion == item.kpiVersion) ||
                                     ^^^^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:319:34: Error: Property 'modelId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                exportProvenance.modelId != semanticModelId ||
                                 ^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:320:34: Error: Property 'modelRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                exportProvenance.modelRevision != semanticModelRevision))) {
                                 ^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:565:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.
Try using a constructor or factory that is 'const'.
            DashboardVisualizationCell(state: VisualizationValueState.missing),
            ^^^^^^^^^^^^^^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:566:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.
Try using a constructor or factory that is 'const'.
            DashboardVisualizationCell(state: VisualizationValueState.unavailable),
            ^^^^^^^^^^^^^^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:740:55: Error: The getter 'resolver' isn't defined for the type '_ProductDashboardPageState'.
 - '_ProductDashboardPageState' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').
Try correcting the name to the name of an existing getter, or defining a getter or field named 'resolver'.
                            _formatScalar(formatters, resolver),
                                                      ^^^^^^^^
lib/dashboard_app.dart:84:63: Error: Constant evaluation error:
          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(
                                                              ^
lib/dashboard_app.dart:85:22: Context: The variable 'gateway' is not a constant, only constant expressions are allowed.
            gateway: gateway,
                     ^
{"testID":7,"error":"Failed to load \"/workspace/work/worker3/apps/dashboard/test/widget/product_dashboard_page_test.dart\":\nCompilation failed for testPath=/workspace/work/worker3/apps/dashboard/test/widget/product_dashboard_page_test.dart: lib/dashboard_app.dart:84:63: Error: Constant expression expected.\nTry inserting 'const'.\n          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(\n                                                              ^^^^^^^^^^^^\ntest/widget/product_dashboard_page_test.dart:140:31: Error: Undefined name 'LogicalKeyboardKey'.\n    await tester.sendKeyEvent(LogicalKeyboardKey.tab);\n                              ^^^^^^^^^^^^^^^^^^\nlib/dashboard_app.dart:49:31: Error: The getter 'sessionPolicy' isn't defined for the type 'DashboardScreenGateway'.\n - 'DashboardScreenGateway' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').\nTry correcting the name to the name of an existing getter, or defining a getter or field named 'sessionPolicy'.\n        !identical(configured.sessionPolicy, policy)) {\n                              ^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:315:31: Error: Property 'dashboardRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n            (exportProvenance.dashboardRevision != layout.revision ||\n                              ^^^^^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:317:38: Error: Property 'kpiId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                    exportProvenance.kpiId == item.kpiId &&\n                                     ^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:318:38: Error: Property 'kpiVersion' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                    exportProvenance.kpiVersion == item.kpiVersion) ||\n                                     ^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:319:34: Error: Property 'modelId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                exportProvenance.modelId != semanticModelId ||\n                                 ^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:320:34: Error: Property 'modelRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                exportProvenance.modelRevision != semanticModelRevision))) {\n                                 ^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:565:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.\nTry using a constructor or factory that is 'const'.\n            DashboardVisualizationCell(state: VisualizationValueState.missing),\n            ^^^^^^^^^^^^^^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:566:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.\nTry using a constructor or factory that is 'const'.\n            DashboardVisualizationCell(state: VisualizationValueState.unavailable),\n            ^^^^^^^^^^^^^^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:740:55: Error: The getter 'resolver' isn't defined for the type '_ProductDashboardPageState'.\n - '_ProductDashboardPageState' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').\nTry correcting the name to the name of an existing getter, or defining a getter or field named 'resolver'.\n                            _formatScalar(formatters, resolver),\n                                                      ^^^^^^^^\nlib/dashboard_app.dart:84:63: Error: Constant evaluation error:\n          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(\n                                                              ^\nlib/dashboard_app.dart:85:22: Context: The variable 'gateway' is not a constant, only constant expressions are allowed.\n            gateway: gateway,\n                     ^\n.","stackTrace":"","isFailure":false,"type":"error","time":35576}
{"testID":7,"result":"error","skipped":false,"hidden":false,"type":"testDone","time":35576}
{"suite":{"id":8,"platform":"vm","path":"/workspace/work/worker3/apps/dashboard/test/widget/dashboard_w06_accessibility_test.dart"},"type":"suite","time":35577}
{"test":{"id":9,"name":"loading /workspace/work/worker3/apps/dashboard/test/widget/dashboard_w06_accessibility_test.dart","suiteID":8,"groupIDs":[],"metadata":{"skip":false,"skipReason":null},"line":null,"column":null,"url":null},"type":"testStart","time":35577}
{"testID":1,"error":"Error: The Dart compiler exited unexpectedly.","stackTrace":"package:flutter_tools/src/base/common.dart 36:3  throwToolExit\npackage:flutter_tools/src/compile.dart 1029:11   DefaultResidentCompiler._compile.<fn>\ndart:async/future_impl.dart 961:45               Future._propagateToListeners.handleValueCallback\ndart:async/future_impl.dart 990:13               Future._propagateToListeners\ndart:async/future_impl.dart 874:9                Future._propagateToListeners\ndart:async/future_impl.dart 732:5                Future._completeWithValue\ndart:async/future_impl.dart 816:7                Future._asyncCompleteWithValue.<fn>\ndart:async/zone.dart 474:14                      Zone.runGuarded\ndart:async/zone.dart 604:18                      Zone.bindCallbackGuarded.<fn>\ndart:async/schedule_microtask.dart 40:35         _microtaskLoop\ndart:async/schedule_microtask.dart 49:5          _startMicrotaskLoop\ndart:isolate-patch/isolate_patch.dart 127:13     _runPendingImmediateCallback\ndart:isolate-patch/isolate_patch.dart 193:5      _RawReceivePort._handleMessage\n","isFailure":false,"type":"error","time":35599}
test/widget/dashboard_w06_accessibility_test.dart:184:57: Error: Undefined name 'SemanticsFlag'.
      expect(tester.getSemantics(regions.first).hasFlag(SemanticsFlag.isFocused), isTrue);
                                                        ^^^^^^^^^^^^^
test/widget/dashboard_w06_accessibility_test.dart:185:57: Error: Undefined name 'SemanticsFlag'.
      expect(tester.getSemantics(regions.first).hasFlag(SemanticsFlag.isFocusable), isTrue);
                                                        ^^^^^^^^^^^^^
test/widget/dashboard_w06_accessibility_test.dart:189:56: Error: Undefined name 'SemanticsFlag'.
      expect(tester.getSemantics(regions.last).hasFlag(SemanticsFlag.isFocused), isTrue);
                                                       ^^^^^^^^^^^^^
test/widget/dashboard_w06_accessibility_test.dart:195:57: Error: Undefined name 'SemanticsFlag'.
      expect(tester.getSemantics(regions.first).hasFlag(SemanticsFlag.isFocused), isTrue);
                                                        ^^^^^^^^^^^^^
test/widget/dashboard_w06_accessibility_test.dart:226:29: Error: Undefined name 'SemanticsFlag'.
      expect(region.hasFlag(SemanticsFlag.isLiveRegion), isTrue);
                            ^^^^^^^^^^^^^
{"testID":9,"error":"Failed to load \"/workspace/work/worker3/apps/dashboard/test/widget/dashboard_w06_accessibility_test.dart\":\nCompilation failed for testPath=/workspace/work/worker3/apps/dashboard/test/widget/dashboard_w06_accessibility_test.dart: test/widget/dashboard_w06_accessibility_test.dart:184:57: Error: Undefined name 'SemanticsFlag'.\n      expect(tester.getSemantics(regions.first).hasFlag(SemanticsFlag.isFocused), isTrue);\n                                                        ^^^^^^^^^^^^^\ntest/widget/dashboard_w06_accessibility_test.dart:185:57: Error: Undefined name 'SemanticsFlag'.\n      expect(tester.getSemantics(regions.first).hasFlag(SemanticsFlag.isFocusable), isTrue);\n                                                        ^^^^^^^^^^^^^\ntest/widget/dashboard_w06_accessibility_test.dart:189:56: Error: Undefined name 'SemanticsFlag'.\n      expect(tester.getSemantics(regions.last).hasFlag(SemanticsFlag.isFocused), isTrue);\n                                                       ^^^^^^^^^^^^^\ntest/widget/dashboard_w06_accessibility_test.dart:195:57: Error: Undefined name 'SemanticsFlag'.\n      expect(tester.getSemantics(regions.first).hasFlag(SemanticsFlag.isFocused), isTrue);\n                                                        ^^^^^^^^^^^^^\ntest/widget/dashboard_w06_accessibility_test.dart:226:29: Error: Undefined name 'SemanticsFlag'.\n      expect(region.hasFlag(SemanticsFlag.isLiveRegion), isTrue);\n                            ^^^^^^^^^^^^^\n.","stackTrace":"","isFailure":false,"type":"error","time":43236}
{"testID":9,"result":"error","skipped":false,"hidden":false,"type":"testDone","time":43237}
{"suite":{"id":10,"platform":"vm","path":"/workspace/work/worker3/apps/dashboard/test/widget/dashboard_scalar_wire_test.dart"},"type":"suite","time":43238}
{"test":{"id":11,"name":"loading /workspace/work/worker3/apps/dashboard/test/widget/dashboard_scalar_wire_test.dart","suiteID":10,"groupIDs":[],"metadata":{"skip":false,"skipReason":null},"line":null,"column":null,"url":null},"type":"testStart","time":43238}
{"testID":1,"error":"Error: The Dart compiler exited unexpectedly.","stackTrace":"package:flutter_tools/src/base/common.dart 36:3  throwToolExit\npackage:flutter_tools/src/compile.dart 1029:11   DefaultResidentCompiler._compile.<fn>\ndart:async/future_impl.dart 961:45               Future._propagateToListeners.handleValueCallback\ndart:async/future_impl.dart 990:13               Future._propagateToListeners\ndart:async/future_impl.dart 874:9                Future._propagateToListeners\ndart:async/future_impl.dart 732:5                Future._completeWithValue\ndart:async/future_impl.dart 816:7                Future._asyncCompleteWithValue.<fn>\ndart:async/zone.dart 474:14                      Zone.runGuarded\ndart:async/zone.dart 604:18                      Zone.bindCallbackGuarded.<fn>\ndart:async/schedule_microtask.dart 40:35         _microtaskLoop\ndart:async/schedule_microtask.dart 49:5          _startMicrotaskLoop\ndart:isolate-patch/isolate_patch.dart 127:13     _runPendingImmediateCallback\ndart:isolate-patch/isolate_patch.dart 193:5      _RawReceivePort._handleMessage\n","isFailure":false,"type":"error","time":43256}

[{"event":"test.startedProcess","params":{"vmServiceUri":null}}]
{"testID":11,"result":"success","skipped":false,"hidden":true,"type":"testDone","time":51894}
{"group":{"id":12,"suiteID":10,"parentID":null,"name":"","metadata":{"skip":false,"skipReason":null},"testCount":3,"line":null,"column":null,"url":null},"type":"group","time":51896}
{"test":{"id":13,"name":"tagged scalar decoding preserves each JSON scalar kind","suiteID":10,"groupIDs":[12],"metadata":{"skip":false,"skipReason":null},"line":5,"column":3,"url":"file:///workspace/work/worker3/apps/dashboard/test/widget/dashboard_scalar_wire_test.dart"},"type":"testStart","time":51897}
{"testID":13,"result":"success","skipped":false,"hidden":false,"type":"testDone","time":51923}
{"test":{"id":14,"name":"decimal chart projection is finite and does not turn underflow into zero","suiteID":10,"groupIDs":[12],"metadata":{"skip":false,"skipReason":null},"line":21,"column":3,"url":"file:///workspace/work/worker3/apps/dashboard/test/widget/dashboard_scalar_wire_test.dart"},"type":"testStart","time":51924}
{"testID":14,"result":"success","skipped":false,"hidden":false,"type":"testDone","time":51928}
{"test":{"id":15,"name":"malformed and untagged scalar JSON is rejected","suiteID":10,"groupIDs":[12],"metadata":{"skip":false,"skipReason":null},"line":29,"column":3,"url":"file:///workspace/work/worker3/apps/dashboard/test/widget/dashboard_scalar_wire_test.dart"},"type":"testStart","time":51928}
{"testID":15,"result":"success","skipped":false,"hidden":false,"type":"testDone","time":51933}
{"suite":{"id":16,"platform":"vm","path":"/workspace/work/worker3/apps/dashboard/test/widget/dashboard_v1_contract_test.dart"},"type":"suite","time":51955}
{"test":{"id":17,"name":"loading /workspace/work/worker3/apps/dashboard/test/widget/dashboard_v1_contract_test.dart","suiteID":16,"groupIDs":[],"metadata":{"skip":false,"skipReason":null},"line":null,"column":null,"url":null},"type":"testStart","time":51955}
test/widget/dashboard_v1_contract_test.dart:713:33: Error: Not a constant expression.
    this.visualizationRecords = _visualizations,
                                ^^^^^^^^^^^^^^^
lib/dashboard_app.dart:84:63: Error: Constant expression expected.
Try inserting 'const'.
          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(
                                                              ^^^^^^^^^^^^
lib/dashboard_app.dart:49:31: Error: The getter 'sessionPolicy' isn't defined for the type 'DashboardScreenGateway'.
 - 'DashboardScreenGateway' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').
Try correcting the name to the name of an existing getter, or defining a getter or field named 'sessionPolicy'.
        !identical(configured.sessionPolicy, policy)) {
                              ^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:315:31: Error: Property 'dashboardRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
            (exportProvenance.dashboardRevision != layout.revision ||
                              ^^^^^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:317:38: Error: Property 'kpiId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                    exportProvenance.kpiId == item.kpiId &&
                                     ^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:318:38: Error: Property 'kpiVersion' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                    exportProvenance.kpiVersion == item.kpiVersion) ||
                                     ^^^^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:319:34: Error: Property 'modelId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                exportProvenance.modelId != semanticModelId ||
                                 ^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:320:34: Error: Property 'modelRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                exportProvenance.modelRevision != semanticModelRevision))) {
                                 ^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:565:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.
Try using a constructor or factory that is 'const'.
            DashboardVisualizationCell(state: VisualizationValueState.missing),
            ^^^^^^^^^^^^^^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:566:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.
Try using a constructor or factory that is 'const'.
            DashboardVisualizationCell(state: VisualizationValueState.unavailable),
            ^^^^^^^^^^^^^^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:740:55: Error: The getter 'resolver' isn't defined for the type '_ProductDashboardPageState'.
 - '_ProductDashboardPageState' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').
Try correcting the name to the name of an existing getter, or defining a getter or field named 'resolver'.
                            _formatScalar(formatters, resolver),
                                                      ^^^^^^^^
lib/dashboard_app.dart:84:63: Error: Constant evaluation error:
          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(
                                                              ^
lib/dashboard_app.dart:85:22: Context: The variable 'gateway' is not a constant, only constant expressions are allowed.
            gateway: gateway,
                     ^
{"testID":17,"error":"Failed to load \"/workspace/work/worker3/apps/dashboard/test/widget/dashboard_v1_contract_test.dart\":\nCompilation failed for testPath=/workspace/work/worker3/apps/dashboard/test/widget/dashboard_v1_contract_test.dart: test/widget/dashboard_v1_contract_test.dart:713:33: Error: Not a constant expression.\n    this.visualizationRecords = _visualizations,\n                                ^^^^^^^^^^^^^^^\nlib/dashboard_app.dart:84:63: Error: Constant expression expected.\nTry inserting 'const'.\n          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(\n                                                              ^^^^^^^^^^^^\nlib/dashboard_app.dart:49:31: Error: The getter 'sessionPolicy' isn't defined for the type 'DashboardScreenGateway'.\n - 'DashboardScreenGateway' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').\nTry correcting the name to the name of an existing getter, or defining a getter or field named 'sessionPolicy'.\n        !identical(configured.sessionPolicy, policy)) {\n                              ^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:315:31: Error: Property 'dashboardRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n            (exportProvenance.dashboardRevision != layout.revision ||\n                              ^^^^^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:317:38: Error: Property 'kpiId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                    exportProvenance.kpiId == item.kpiId &&\n                                     ^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:318:38: Error: Property 'kpiVersion' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                    exportProvenance.kpiVersion == item.kpiVersion) ||\n                                     ^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:319:34: Error: Property 'modelId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                exportProvenance.modelId != semanticModelId ||\n                                 ^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:320:34: Error: Property 'modelRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                exportProvenance.modelRevision != semanticModelRevision))) {\n                                 ^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:565:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.\nTry using a constructor or factory that is 'const'.\n            DashboardVisualizationCell(state: VisualizationValueState.missing),\n            ^^^^^^^^^^^^^^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:566:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.\nTry using a constructor or factory that is 'const'.\n            DashboardVisualizationCell(state: VisualizationValueState.unavailable),\n            ^^^^^^^^^^^^^^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:740:55: Error: The getter 'resolver' isn't defined for the type '_ProductDashboardPageState'.\n - '_ProductDashboardPageState' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').\nTry correcting the name to the name of an existing getter, or defining a getter or field named 'resolver'.\n                            _formatScalar(formatters, resolver),\n                                                      ^^^^^^^^\nlib/dashboard_app.dart:84:63: Error: Constant evaluation error:\n          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(\n                                                              ^\nlib/dashboard_app.dart:85:22: Context: The variable 'gateway' is not a constant, only constant expressions are allowed.\n            gateway: gateway,\n                     ^\n.","stackTrace":"","isFailure":false,"type":"error","time":52958}
{"testID":17,"result":"error","skipped":false,"hidden":false,"type":"testDone","time":52958}
{"suite":{"id":18,"platform":"vm","path":"/workspace/work/worker3/apps/dashboard/test/widget/dashboard_home_page_test.dart"},"type":"suite","time":52959}
{"test":{"id":19,"name":"loading /workspace/work/worker3/apps/dashboard/test/widget/dashboard_home_page_test.dart","suiteID":18,"groupIDs":[],"metadata":{"skip":false,"skipReason":null},"line":null,"column":null,"url":null},"type":"testStart","time":52959}
{"testID":1,"error":"Error: The Dart compiler exited unexpectedly.","stackTrace":"package:flutter_tools/src/base/common.dart 36:3  throwToolExit\npackage:flutter_tools/src/compile.dart 1029:11   DefaultResidentCompiler._compile.<fn>\ndart:async/future_impl.dart 961:45               Future._propagateToListeners.handleValueCallback\ndart:async/future_impl.dart 990:13               Future._propagateToListeners\ndart:async/future_impl.dart 874:9                Future._propagateToListeners\ndart:async/future_impl.dart 732:5                Future._completeWithValue\ndart:async/future_impl.dart 816:7                Future._asyncCompleteWithValue.<fn>\ndart:async/zone.dart 474:14                      Zone.runGuarded\ndart:async/zone.dart 604:18                      Zone.bindCallbackGuarded.<fn>\ndart:async/schedule_microtask.dart 40:35         _microtaskLoop\ndart:async/schedule_microtask.dart 49:5          _startMicrotaskLoop\ndart:isolate-patch/isolate_patch.dart 127:13     _runPendingImmediateCallback\ndart:isolate-patch/isolate_patch.dart 193:5      _RawReceivePort._handleMessage\n","isFailure":false,"type":"error","time":52980}
lib/dashboard_app.dart:84:63: Error: Constant expression expected.
Try inserting 'const'.
          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(
                                                              ^^^^^^^^^^^^
test/widget/dashboard_home_page_test.dart:24:28: Error: Undefined name 'SemanticsFlag'.
    expect(heading.hasFlag(SemanticsFlag.isHeader), isTrue);
                           ^^^^^^^^^^^^^
lib/dashboard_app.dart:49:31: Error: The getter 'sessionPolicy' isn't defined for the type 'DashboardScreenGateway'.
 - 'DashboardScreenGateway' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').
Try correcting the name to the name of an existing getter, or defining a getter or field named 'sessionPolicy'.
        !identical(configured.sessionPolicy, policy)) {
                              ^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:315:31: Error: Property 'dashboardRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
            (exportProvenance.dashboardRevision != layout.revision ||
                              ^^^^^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:317:38: Error: Property 'kpiId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                    exportProvenance.kpiId == item.kpiId &&
                                     ^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:318:38: Error: Property 'kpiVersion' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                    exportProvenance.kpiVersion == item.kpiVersion) ||
                                     ^^^^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:319:34: Error: Property 'modelId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                exportProvenance.modelId != semanticModelId ||
                                 ^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:320:34: Error: Property 'modelRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.
 - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').
Try accessing using ?. instead.
                exportProvenance.modelRevision != semanticModelRevision))) {
                                 ^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.
See https://dart.dev/go/non-promo-public-field
  final DashboardExportProvenance? exportProvenance;
                                   ^
lib/screens/product_dashboard_page.dart:565:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.
Try using a constructor or factory that is 'const'.
            DashboardVisualizationCell(state: VisualizationValueState.missing),
            ^^^^^^^^^^^^^^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:566:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.
Try using a constructor or factory that is 'const'.
            DashboardVisualizationCell(state: VisualizationValueState.unavailable),
            ^^^^^^^^^^^^^^^^^^^^^^^^^^
lib/screens/product_dashboard_page.dart:740:55: Error: The getter 'resolver' isn't defined for the type '_ProductDashboardPageState'.
 - '_ProductDashboardPageState' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').
Try correcting the name to the name of an existing getter, or defining a getter or field named 'resolver'.
                            _formatScalar(formatters, resolver),
                                                      ^^^^^^^^
lib/dashboard_app.dart:84:63: Error: Constant evaluation error:
          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(
                                                              ^
lib/dashboard_app.dart:85:22: Context: The variable 'gateway' is not a constant, only constant expressions are allowed.
            gateway: gateway,
                     ^
{"testID":19,"error":"Failed to load \"/workspace/work/worker3/apps/dashboard/test/widget/dashboard_home_page_test.dart\":\nCompilation failed for testPath=/workspace/work/worker3/apps/dashboard/test/widget/dashboard_home_page_test.dart: lib/dashboard_app.dart:84:63: Error: Constant expression expected.\nTry inserting 'const'.\n          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(\n                                                              ^^^^^^^^^^^^\ntest/widget/dashboard_home_page_test.dart:24:28: Error: Undefined name 'SemanticsFlag'.\n    expect(heading.hasFlag(SemanticsFlag.isHeader), isTrue);\n                           ^^^^^^^^^^^^^\nlib/dashboard_app.dart:49:31: Error: The getter 'sessionPolicy' isn't defined for the type 'DashboardScreenGateway'.\n - 'DashboardScreenGateway' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').\nTry correcting the name to the name of an existing getter, or defining a getter or field named 'sessionPolicy'.\n        !identical(configured.sessionPolicy, policy)) {\n                              ^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:315:31: Error: Property 'dashboardRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n            (exportProvenance.dashboardRevision != layout.revision ||\n                              ^^^^^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:317:38: Error: Property 'kpiId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                    exportProvenance.kpiId == item.kpiId &&\n                                     ^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:318:38: Error: Property 'kpiVersion' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                    exportProvenance.kpiVersion == item.kpiVersion) ||\n                                     ^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:319:34: Error: Property 'modelId' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                exportProvenance.modelId != semanticModelId ||\n                                 ^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:320:34: Error: Property 'modelRevision' cannot be accessed on 'DashboardExportProvenance?' because it is potentially null.\n - 'DashboardExportProvenance' is from 'package:dashboard/widgets/dashboard_provenance.dart' ('lib/widgets/dashboard_provenance.dart').\nTry accessing using ?. instead.\n                exportProvenance.modelRevision != semanticModelRevision))) {\n                                 ^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:334:36: Context: 'exportProvenance' refers to a public property so it couldn't be promoted.\nSee https://dart.dev/go/non-promo-public-field\n  final DashboardExportProvenance? exportProvenance;\n                                   ^\nlib/screens/product_dashboard_page.dart:565:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.\nTry using a constructor or factory that is 'const'.\n            DashboardVisualizationCell(state: VisualizationValueState.missing),\n            ^^^^^^^^^^^^^^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:566:13: Error: Cannot invoke a non-'const' constructor where a const expression is expected.\nTry using a constructor or factory that is 'const'.\n            DashboardVisualizationCell(state: VisualizationValueState.unavailable),\n            ^^^^^^^^^^^^^^^^^^^^^^^^^^\nlib/screens/product_dashboard_page.dart:740:55: Error: The getter 'resolver' isn't defined for the type '_ProductDashboardPageState'.\n - '_ProductDashboardPageState' is from 'package:dashboard/screens/product_dashboard_page.dart' ('lib/screens/product_dashboard_page.dart').\nTry correcting the name to the name of an existing getter, or defining a getter or field named 'resolver'.\n                            _formatScalar(formatters, resolver),\n                                                      ^^^^^^^^\nlib/dashboard_app.dart:84:63: Error: Constant evaluation error:\n          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(\n                                                              ^\nlib/dashboard_app.dart:85:22: Context: The variable 'gateway' is not a constant, only constant expressions are allowed.\n            gateway: gateway,\n                     ^\n.","stackTrace":"","isFailure":false,"type":"error","time":54811}
{"testID":19,"result":"error","skipped":false,"hidden":false,"type":"testDone","time":54815}
{"suite":{"id":20,"platform":"vm","path":"/workspace/work/worker3/apps/dashboard/test/widget/dashboard_visualizations_test.dart"},"type":"suite","time":54816}
{"test":{"id":21,"name":"loading /workspace/work/worker3/apps/dashboard/test/widget/dashboard_visualizations_test.dart","suiteID":20,"groupIDs":[],"metadata":{"skip":false,"skipReason":null},"line":null,"column":null,"url":null},"type":"testStart","time":54816}
{"testID":1,"error":"Error: The Dart compiler exited unexpectedly.","stackTrace":"package:flutter_tools/src/base/common.dart 36:3  throwToolExit\npackage:flutter_tools/src/compile.dart 1029:11   DefaultResidentCompiler._compile.<fn>\ndart:async/future_impl.dart 961:45               Future._propagateToListeners.handleValueCallback\ndart:async/future_impl.dart 990:13               Future._propagateToListeners\ndart:async/future_impl.dart 874:9                Future._propagateToListeners\ndart:async/future_impl.dart 732:5                Future._completeWithValue\ndart:async/future_impl.dart 816:7                Future._asyncCompleteWithValue.<fn>\ndart:async/zone.dart 474:14                      Zone.runGuarded\ndart:async/zone.dart 604:18                      Zone.bindCallbackGuarded.<fn>\ndart:async/schedule_microtask.dart 40:35         _microtaskLoop\ndart:async/schedule_microtask.dart 49:5          _startMicrotaskLoop\ndart:isolate-patch/isolate_patch.dart 127:13     _runPendingImmediateCallback\ndart:isolate-patch/isolate_patch.dart 193:5      _RawReceivePort._handleMessage\n","isFailure":false,"type":"error","time":54832}

[{"event":"test.startedProcess","params":{"vmServiceUri":null}}]
{"testID":21,"result":"success","skipped":false,"hidden":true,"type":"testDone","time":56634}
{"group":{"id":22,"suiteID":20,"parentID":null,"name":"","metadata":{"skip":false,"skipReason":null},"testCount":4,"line":null,"column":null,"url":null},"type":"group","time":56635}
{"test":{"id":23,"name":"KPI widget preserves stable widget identity and numeric zero","suiteID":20,"groupIDs":[22],"metadata":{"skip":false,"skipReason":null},"line":174,"column":5,"url":"package:flutter_test/src/widget_tester.dart","root_line":19,"root_column":3,"root_url":"file:///workspace/work/worker3/apps/dashboard/test/widget/dashboard_visualizations_test.dart"},"type":"testStart","time":56635}
{"testID":23,"result":"success","skipped":false,"hidden":false,"type":"testDone","time":57179}
{"test":{"id":24,"name":"missing KPI value displays its state without formatting a number","suiteID":20,"groupIDs":[22],"metadata":{"skip":false,"skipReason":null},"line":174,"column":5,"url":"package:flutter_test/src/widget_tester.dart","root_line":52,"root_column":3,"root_url":"file:///workspace/work/worker3/apps/dashboard/test/widget/dashboard_visualizations_test.dart"},"type":"testStart","time":57180}
{"testID":24,"result":"success","skipped":false,"hidden":false,"type":"testDone","time":57211}
{"test":{"id":25,"name":"chart widget displays partial status and keeps stale point marked","suiteID":20,"groupIDs":[22],"metadata":{"skip":false,"skipReason":null},"line":174,"column":5,"url":"package:flutter_test/src/widget_tester.dart","root_line":79,"root_column":3,"root_url":"file:///workspace/work/worker3/apps/dashboard/test/widget/dashboard_visualizations_test.dart"},"type":"testStart","time":57212}
{"testID":25,"result":"success","skipped":false,"hidden":false,"type":"testDone","time":57254}
{"test":{"id":26,"name":"table widget keeps tagged unavailable cells and does not invent zero","suiteID":20,"groupIDs":[22],"metadata":{"skip":false,"skipReason":null},"line":174,"column":5,"url":"package:flutter_test/src/widget_tester.dart","root_line":140,"root_column":3,"root_url":"file:///workspace/work/worker3/apps/dashboard/test/widget/dashboard_visualizations_test.dart"},"type":"testStart","time":57254}
{"testID":26,"result":"success","skipped":false,"hidden":false,"type":"testDone","time":57336}
{"suite":{"id":27,"platform":"vm","path":"/workspace/work/worker3/apps/dashboard/test/widget/dashboard_provenance_test.dart"},"type":"suite","time":57345}
{"test":{"id":28,"name":"loading /workspace/work/worker3/apps/dashboard/test/widget/dashboard_provenance_test.dart","suiteID":27,"groupIDs":[],"metadata":{"skip":false,"skipReason":null},"line":null,"column":null,"url":null},"type":"testStart","time":57345}

[{"event":"test.startedProcess","params":{"vmServiceUri":null}}]
{"testID":28,"result":"success","skipped":false,"hidden":true,"type":"testDone","time":57825}
{"group":{"id":29,"suiteID":27,"parentID":null,"name":"","metadata":{"skip":false,"skipReason":null},"testCount":2,"line":null,"column":null,"url":null},"type":"group","time":57825}
{"test":{"id":30,"name":"shows allowlisted revisions, lineage, and page completeness","suiteID":27,"groupIDs":[29],"metadata":{"skip":false,"skipReason":null},"line":174,"column":5,"url":"package:flutter_test/src/widget_tester.dart","root_line":25,"root_column":3,"root_url":"file:///workspace/work/worker3/apps/dashboard/test/widget/dashboard_provenance_test.dart"},"type":"testStart","time":57825}
{"testID":30,"result":"success","skipped":false,"hidden":false,"type":"testDone","time":58299}
{"test":{"id":31,"name":"rejects non-UTC or duplicate lineage metadata","suiteID":27,"groupIDs":[29],"metadata":{"skip":false,"skipReason":null},"line":51,"column":3,"url":"file:///workspace/work/worker3/apps/dashboard/test/widget/dashboard_provenance_test.dart"},"type":"testStart","time":58299}
{"testID":31,"result":"success","skipped":false,"hidden":false,"type":"testDone","time":58309}
{"success":false,"type":"done","time":58319}
~~~~

## `manager-node.log`

~~~~text
✔ manual test workflow exposes only workflow_dispatch (7.288218ms)
✔ manual inputs constrain suite choices and require one full revision (1.049286ms)
✔ test execution requires matching owner grant and environment approval (0.819315ms)
✔ execution uses least privilege, bounded jobs, safe checkout, and the app test tree (1.180097ms)
✔ T06 smoke runner rejects existing project resources before cleanup ownership (0.522624ms)
✔ decision fallback selects only open owner-decision issues (2.371037ms)
✔ central report timestamps distinguish stale and unavailable values (0.488741ms)
✔ decision fallback pagination stays on the same repository collection (2.800029ms)
✔ GitHub API failures remain errors instead of becoming empty decision data (0.367914ms)
✔ independent fresh empty snapshot supports clear state regardless of metrics (2.033841ms)
✔ stale empty or failed snapshot is unknown, not clear (0.198143ms)
✔ stale open request remains visible without claiming freshness (0.234214ms)
✔ reject external links and future timestamp beyond clock tolerance (0.241539ms)
✔ source registry accepts distinct positive W01 sources and rejects unsafe identifiers (0.440942ms)
✔ fresh publisher snapshot needs exactly one fetch and no GitHub API calls (0.907268ms)
✔ failed publisher and fallback preserve previously known requests (0.644784ms)
✔ open issue remains open despite separately resolved registry record (0.732021ms)
✔ owner summary separates reviewed development from acceptance (1.350843ms)
✔ absence of current data never asserts no requests (0.189002ms)
✔ explicit open decision is surfaced even when manager completed a task (0.188594ms)
✔ structured request deduplicates against issue and newer resolution clears record (0.672264ms)
✔ stale and explicitly unreported workers remain distinct (0.320156ms)
✔ mission status and recorded-task ratio stay separate from project and acceptance points (1.220914ms)
✔ stale mission keeps last known status and ratio visibly stale (0.257108ms)
✔ future-dated active mission task is displayed as stale (0.160892ms)
✔ fresh central report separates reviewed implementation and acceptance (1.324002ms)
✔ stale and incomplete snapshots are rejected (0.302053ms)
✔ invalid weighted totals are rejected (0.489239ms)
✔ mission telemetry is optional for older central reports (0.273067ms)
✔ valid mission state validates task counts, freshness, and safe evidence (1.055293ms)
✔ browser reads only the centrally published state (1.309332ms)
✔ decision parser accepts only owner-authored owner_request records (1.571988ms)
✔ latest duplicate decision record by report ID wins and malformed records are ignored (0.358485ms)
✔ source registry selects a safe configured reporting branch (1.183622ms)
✔ renders untrusted labels as text and restricts repository links (1.28921ms)
✔ counts only fresh assigned and in-progress reports as active (0.434125ms)
✔ marks worker and task reports older than 120 minutes visibly stale (0.204656ms)
✔ shows a manager task only for an active matching checkpoint (0.158506ms)
✔ browser reads central project state and keeps decision fallback separate (0.312153ms)
✔ inline snapshot is labeled stale until the central report refreshes (0.450724ms)
✔ Arabic owner view exposes mission status and recorded-task ratio separately (0.489256ms)
ℹ tests 41
ℹ suites 0
ℹ pass 41
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 612.617975
~~~~

## `manager-progress-python.log`

~~~~text
.....FF................F.....F........F...                               [100%]
=================================== FAILURES ===================================
_______ MissionTests.test_future_dated_in_progress_worker_is_not_active ________

self = <test_mission_team.MissionTests testMethod=test_future_dated_in_progress_worker_is_not_active>

    def test_future_dated_in_progress_worker_is_not_active(self):
        scope={"phases":[{"id":"P01","name":"Foundation","leaves":[
            {"id":"P01-T03-L01","points":10,"depends_on":[]}
        ]}]}
        progress={"evidence":[]}
        workers=[worker("W01-FINAL","new","P01-T03-L01","in_progress","2026-12-05T15:00:00Z")]
    
>       result=p.queue(scope,progress,workers,{"currentTaskId":None},NOW)

tools/progress/tests/test_mission_team.py:160: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

scope = {'phases': [{'id': 'P01', 'leaves': [{'depends_on': [], 'id': 'P01-T03-L01', 'points': 10}], 'name': 'Foundation'}]}
progress = {'evidence': []}
workers = [{'scope_id': 'W01-FINAL', 'status': 'in_progress', 'task_id': 'P01-T03-L01', 'timestamp_utc': '2026-12-05T15:00:00Z', ...}]
activity = {'currentTaskId': None}, now = 1796452800000

    def queue(scope, progress, workers, activity, now):
        ev={r["leaf_id"]:r for r in progress["evidence"]}
        tasks,counts=[],dict.fromkeys(("accepted","implemented","reviewed","delivered","blocked","ready","in_progress","planned","stale"),0)
        for p in scope["phases"]:
            for l in p["leaves"]:
                ident=l["id"]
                w=max((w for w in workers if w.get("task_id")==ident),key=lambda x:timestamp(x["timestamp_utc"]),default=None)
                age=now-int(timestamp(w["timestamp_utc"])*1000) if w else None
                fresh=bool(w and 0<=age<=7200000)
                unmet=[d for d in l.get("depends_on",[]) if d not in ev]
                if ident in ev:
                    status="accepted" if ev[ident].get("accepted") else "implemented"
                elif fresh and w.get("status")=="blocked":
                    status="blocked"
                elif fresh and w.get("status") in ("assigned","in_progress") or activity.get("currentTaskId")==ident:
                    status="blocked" if unmet else "in_progress"
                elif fresh and w.get("status") in ("reviewed","delivered"):
                    status="delivered"
                elif unmet or p["id"]!="P01":
                    status="planned"
                elif w and not fresh:
                    status="stale"
                else:
                    status="ready"
                counts[status]+=1
                tasks.append({"id":ident,"phase_id":p["id"],"phase_name":p["name"],"points":l["points"],"status":status,
                              "worker_ids":[w["worker_id"]] if w else [],"worker_stale":bool(w and not fresh and w.get("status") in ("assigned","in_progress")),
                              "report_time":w.get("timestamp_utc") if w else None,"report_url":w.get("evidence") if w else ev.get(ident,{}).get("evidence"),"unmet_dependencies":unmet})
>       return {"scope_id":scope["scope_id"],"tasks":tasks,"counts":counts,"manager_task_id":activity.get("currentTaskId")}
E       KeyError: 'scope_id'

tools/progress/publish_project_state.py:397: KeyError
_ MissionTests.test_future_worker_and_checkpoint_reports_do_not_enter_mission_counts _

self = <test_mission_team.MissionTests testMethod=test_future_worker_and_checkpoint_reports_do_not_enter_mission_counts>

    def test_future_worker_and_checkpoint_reports_do_not_enter_mission_counts(self):
        roles=["integration_foundation","progress_dashboard","acceptance_readiness"]
        future="2026-12-05T15:00:00Z"
        rows=[{**checkpoint("W01-FINAL",T1),"authorized_worker_roles":roles},
              worker("W01-FINAL","integration_foundation","W01F-W1","reviewed",T2),
              worker("W01-FINAL","progress_dashboard","W01F-W2","in_progress",future),
              checkpoint("W01-FINAL",future,"completed")]
    
        mission=p.mission_state(rows,NOW)
        workers,events,activity=p.team(rows,[],{},NOW)
    
        self.assertEqual((mission["checkpoint_status"],mission["registered"],mission["delivered"]),("active",1,1))
>       self.assertEqual([w["worker_id"] for w in workers],["integration_foundation"])
E       AssertionError: Lists differ: ['integration_foundation', 'progress_dashboard', 'acceptance_readiness'] != ['integration_foundation']
E       
E       First list contains 2 additional elements.
E       First extra element 1:
E       'progress_dashboard'
E       
E       - ['integration_foundation', 'progress_dashboard', 'acceptance_readiness']
E       + ['integration_foundation']

tools/progress/tests/test_mission_team.py:121: AssertionError
_ ReconciliationTests.test_acceptance_requires_separate_owner_record_for_exact_integration_sha _

self = <test_project_state_publisher.ReconciliationTests testMethod=test_acceptance_requires_separate_owner_record_for_exact_integration_sha>

    def test_acceptance_requires_separate_owner_record_for_exact_integration_sha(self):
        scope, rows, notes, _, get = self._valid_evidence()
        acceptance_url = p.WEB + "issues/11#issuecomment-901"
        notes["/issues/comments/901"] = {
            "user": {"login": "abedkilany"}, "html_url": acceptance_url,
            "issue_url": p.API + "/issues/11",
            "body": f"LEAD ACCEPTANCE\nP01-T03-L01\n{OLD}",
        }
        rows.append({"type": "acceptance", "scope_id": "scope",
                     "leaf_id": "P01-T03-L01", "status": "accepted",
                     "integration_sha": OLD, "lead_evidence": acceptance_url})
    
>       progress, warnings = p.reconcile(scope, rows, get)

tools/progress/tests/test_project_state_publisher.py:166: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

scope = {'approval': {'state': 'approved'}, 'denominator_points': 10, 'phases': [{'id': 'P01', 'leaves': [{'id': 'P01-T03-L01', 'points': 10}], 'name': 'Foundation', 'points': 10}], 'scope_id': 'scope', ...}
rows = [{'head_sha': 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'integration_ref': 'integration/w01-final', 'integration_sha...tps://github.com/abedkilany/Dashboard/issues/11#issuecomment-901', 'leaf_id': 'P01-T03-L01', 'scope_id': 'scope', ...}]
get = <function ReconciliationTests._valid_evidence.<locals>.get at 0x7f514f2219e0>

    def reconcile(scope, rows, get):
        leaves = {l["id"]: l for p in scope["phases"] for l in p["leaves"]}
        if (scope.get("status") != "approved" or scope.get("approval", {}).get("state") != "approved"
            or len(leaves) != sum(len(p["leaves"]) for p in scope["phases"])
            or any(not LEAF.fullmatch(k) or type(v["points"]) is not int or v["points"] <= 0 for k,v in leaves.items())
            or sum(v["points"] for v in leaves.values()) != scope["denominator_points"]
            or any(p["points"] != sum(l["points"] for l in p["leaves"]) for p in scope["phases"])):
            raise ValueError("Invalid approved scope")
        ev, warnings = {}, []
        for r in scope.get("legacy_mapping", []):
            l = leaves.get(r.get("leaf_id"))
            if l and r.get("points") == l["points"] and r.get("reviewed_implementation") is True and SHA.fullmatch(str(r.get("integration_sha"))) and NOTE.fullmatch(str(r.get("evidence"))):
                ev[l["id"]] = {**r, "test_authoring": "not_applicable" if r.get("tests_applicable") is False else "unknown"}
        for leaf, r in latest(rows, "delivery", "leaf_id").items():
            old, ref, number = r.get("integration_sha"), r.get("integration_ref"), r.get("pr_number")
            if (leaf not in leaves or r.get("scope_id") != scope["scope_id"] or r.get("status") != "implemented"
                or r.get("test_authoring") not in ("reviewed", "not_applicable") or type(number) is not int or number < 1
                or not SHA.fullmatch(str(old)) or not SHA.fullmatch(str(r.get("head_sha")))
                or not REF.fullmatch(str(ref)) or ".." in ref or "//" in ref):
                continue
            matches = [m for m in rows if m.get("type") == "manager_review" and m.get("status") == "reviewed"
                       and m.get("leaf_id") == leaf and m.get("scope_id") == scope["scope_id"]
                       and m.get("integration_sha") == old and m.get("integration_ref") == ref
                       and m.get("manager_review_evidence") == r.get("manager_review_evidence")]
            if not matches or r.get("manager_review_status") != "reviewed" or not valid_note(r.get("manager_review_evidence"), "MANAGER REVIEW: REVIEWED", leaf, old, get):
                warnings.append("Review evidence not verified: " + leaf)
                continue
            pr = get("/pulls/" + str(number))
            h = pr.get("head", {})
            if pr.get("base", {}).get("ref") != "main" or (h.get("repo") or {}).get("full_name") != REPO:
                warnings.append("Pull request identity mismatch: " + leaf)
                continue
            head = h.get("sha")
            if pr.get("state") == "open" and h.get("ref") == ref and r["head_sha"] == old:
                actual = get("/branches/" + urllib.parse.quote(ref, safe="")).get("commit", {}).get("sha")
                valid = head == actual and unchanged(old, head, get)
            elif pr.get("merged") is True:
                valid = (pr.get("merge_commit_sha") == old and head == r["head_sha"]) or (
                    r["head_sha"] == old and unchanged(old, head, get))
            else:
                valid = False
            if not valid:
                warnings.append("Changed or unverified integration: " + leaf)
                continue
            accepted = any(a.get("type") == "acceptance" and a.get("scope_id") == scope["scope_id"]
                           and a.get("leaf_id") == leaf and a.get("status") == "accepted"
                           and a.get("integration_sha") == old and valid_note(a.get("lead_evidence"), "LEAD ACCEPTANCE", leaf, old, get) for a in rows)
            ev[leaf] = {"leaf_id": leaf, "points": leaves[leaf]["points"], "accepted": accepted,
                        "verified": True, "manager_review_verified": True, "integration_sha": old,
>                       "current_head": head, "evidence": r["evidence"], "status": "implemented",
                        "test_authoring": r["test_authoring"], "execution_status": r.get("execution_status", "UNKNOWN")}
E           KeyError: 'evidence'

tools/progress/publish_project_state.py:166: KeyError
_ ReconciliationTests.test_open_pr_must_match_main_base_repository_and_integration_ref _

self = <test_project_state_publisher.ReconciliationTests testMethod=test_open_pr_must_match_main_base_repository_and_integration_ref>

    def test_open_pr_must_match_main_base_repository_and_integration_ref(self):
        for change in (
            {"base": {"ref": "develop"}},
            {"head": {"repo": {"full_name": "fork/Dashboard"},
                      "ref": "integration/w01-final", "sha": OLD}},
            {"head": {"repo": {"full_name": p.REPO},
                      "ref": "integration/other", "sha": OLD}},
            {"head": {"repo": {"full_name": p.REPO},
                      "ref": "integration/w01-final", "sha": HEAD}},
        ):
            with self.subTest(change=change):
                scope, rows, _, pull, get = self._valid_evidence()
                pull.update(change)
                progress, warnings = p.reconcile(scope, rows, get)
                self.assertEqual(progress["implemented"], 0)
>               self.assertTrue(any("PR" in warning or "integration" in warning for warning in warnings))
E               AssertionError: False is not true

tools/progress/tests/test_project_state_publisher.py:152: AssertionError
_ ReconciliationTests.test_verified_reviewed_open_pr_counts_implementation_but_not_acceptance _

self = <test_project_state_publisher.ReconciliationTests testMethod=test_verified_reviewed_open_pr_counts_implementation_but_not_acceptance>

    def test_verified_reviewed_open_pr_counts_implementation_but_not_acceptance(self):
        scope, rows, _, _, get = self._valid_evidence()
    
>       progress, warnings = p.reconcile(scope, rows, get)

tools/progress/tests/test_project_state_publisher.py:107: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

scope = {'approval': {'state': 'approved'}, 'denominator_points': 10, 'phases': [{'id': 'P01', 'leaves': [{'id': 'P01-T03-L01', 'points': 10}], 'name': 'Foundation', 'points': 10}], 'scope_id': 'scope', ...}
rows = [{'head_sha': 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'integration_ref': 'integration/w01-final', 'integration_sha...: 'P01-T03-L01', 'manager_review_evidence': 'https://github.com/abedkilany/Dashboard/issues/11#issuecomment-900', ...}]
get = <function ReconciliationTests._valid_evidence.<locals>.get at 0x7f514f2232e0>

    def reconcile(scope, rows, get):
        leaves = {l["id"]: l for p in scope["phases"] for l in p["leaves"]}
        if (scope.get("status") != "approved" or scope.get("approval", {}).get("state") != "approved"
            or len(leaves) != sum(len(p["leaves"]) for p in scope["phases"])
            or any(not LEAF.fullmatch(k) or type(v["points"]) is not int or v["points"] <= 0 for k,v in leaves.items())
            or sum(v["points"] for v in leaves.values()) != scope["denominator_points"]
            or any(p["points"] != sum(l["points"] for l in p["leaves"]) for p in scope["phases"])):
            raise ValueError("Invalid approved scope")
        ev, warnings = {}, []
        for r in scope.get("legacy_mapping", []):
            l = leaves.get(r.get("leaf_id"))
            if l and r.get("points") == l["points"] and r.get("reviewed_implementation") is True and SHA.fullmatch(str(r.get("integration_sha"))) and NOTE.fullmatch(str(r.get("evidence"))):
                ev[l["id"]] = {**r, "test_authoring": "not_applicable" if r.get("tests_applicable") is False else "unknown"}
        for leaf, r in latest(rows, "delivery", "leaf_id").items():
            old, ref, number = r.get("integration_sha"), r.get("integration_ref"), r.get("pr_number")
            if (leaf not in leaves or r.get("scope_id") != scope["scope_id"] or r.get("status") != "implemented"
                or r.get("test_authoring") not in ("reviewed", "not_applicable") or type(number) is not int or number < 1
                or not SHA.fullmatch(str(old)) or not SHA.fullmatch(str(r.get("head_sha")))
                or not REF.fullmatch(str(ref)) or ".." in ref or "//" in ref):
                continue
            matches = [m for m in rows if m.get("type") == "manager_review" and m.get("status") == "reviewed"
                       and m.get("leaf_id") == leaf and m.get("scope_id") == scope["scope_id"]
                       and m.get("integration_sha") == old and m.get("integration_ref") == ref
                       and m.get("manager_review_evidence") == r.get("manager_review_evidence")]
            if not matches or r.get("manager_review_status") != "reviewed" or not valid_note(r.get("manager_review_evidence"), "MANAGER REVIEW: REVIEWED", leaf, old, get):
                warnings.append("Review evidence not verified: " + leaf)
                continue
            pr = get("/pulls/" + str(number))
            h = pr.get("head", {})
            if pr.get("base", {}).get("ref") != "main" or (h.get("repo") or {}).get("full_name") != REPO:
                warnings.append("Pull request identity mismatch: " + leaf)
                continue
            head = h.get("sha")
            if pr.get("state") == "open" and h.get("ref") == ref and r["head_sha"] == old:
                actual = get("/branches/" + urllib.parse.quote(ref, safe="")).get("commit", {}).get("sha")
                valid = head == actual and unchanged(old, head, get)
            elif pr.get("merged") is True:
                valid = (pr.get("merge_commit_sha") == old and head == r["head_sha"]) or (
                    r["head_sha"] == old and unchanged(old, head, get))
            else:
                valid = False
            if not valid:
                warnings.append("Changed or unverified integration: " + leaf)
                continue
            accepted = any(a.get("type") == "acceptance" and a.get("scope_id") == scope["scope_id"]
                           and a.get("leaf_id") == leaf and a.get("status") == "accepted"
                           and a.get("integration_sha") == old and valid_note(a.get("lead_evidence"), "LEAD ACCEPTANCE", leaf, old, get) for a in rows)
            ev[leaf] = {"leaf_id": leaf, "points": leaves[leaf]["points"], "accepted": accepted,
                        "verified": True, "manager_review_verified": True, "integration_sha": old,
>                       "current_head": head, "evidence": r["evidence"], "status": "implemented",
                        "test_authoring": r["test_authoring"], "execution_status": r.get("execution_status", "UNKNOWN")}
E           KeyError: 'evidence'

tools/progress/publish_project_state.py:166: KeyError
- generated xml file: /workspace/work/w08-evidence/manager-progress-python.xml -
=========================== short test summary info ============================
FAILED tools/progress/tests/test_mission_team.py::MissionTests::test_future_dated_in_progress_worker_is_not_active
FAILED tools/progress/tests/test_mission_team.py::MissionTests::test_future_worker_and_checkpoint_reports_do_not_enter_mission_counts
FAILED tools/progress/tests/test_project_state_publisher.py::ReconciliationTests::test_acceptance_requires_separate_owner_record_for_exact_integration_sha
FAILED tools/progress/tests/test_project_state_publisher.py::ReconciliationTests::test_open_pr_must_match_main_base_repository_and_integration_ref
FAILED tools/progress/tests/test_project_state_publisher.py::ReconciliationTests::test_verified_reviewed_open_pr_counts_implementation_but_not_acceptance
5 failed, 37 passed in 0.16s
~~~~

## `manager-integration.log`

~~~~text

==================================== ERRORS ====================================
____ ERROR collecting tests/dashboard/test_w06_integration_specification.py ____
ImportError while importing test module '/workspace/Dashboard/tests/dashboard/test_w06_integration_specification.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
tests/dashboard/test_w06_integration_specification.py:84: in <module>
    from dashboard_api.main import create_app
src/dashboard_api/main.py:10: in <module>
    from starlette.types import RequestResponseEndpoint
E   ImportError: cannot import name 'RequestResponseEndpoint' from 'starlette.types' (/tmp/w08-worker1-venv/lib/python3.12/site-packages/starlette/types.py)
_ ERROR collecting tests/dashboard/test_visualization_export_service_integration_specification.py _
ImportError while importing test module '/workspace/Dashboard/tests/dashboard/test_visualization_export_service_integration_specification.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/opt/codex/runtimes/codex-primary-runtime/dependencies/python/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
tests/dashboard/test_visualization_export_service_integration_specification.py:24: in <module>
    from test_w06_integration_specification import (
tests/dashboard/test_w06_integration_specification.py:84: in <module>
    from dashboard_api.main import create_app
src/dashboard_api/main.py:10: in <module>
    from starlette.types import RequestResponseEndpoint
E   ImportError: cannot import name 'RequestResponseEndpoint' from 'starlette.types' (/tmp/w08-worker1-venv/lib/python3.12/site-packages/starlette/types.py)
=============================== warnings summary ===============================
../../tmp/w08-worker1-venv/lib/python3.12/site-packages/starlette/testclient.py:37
  /tmp/w08-worker1-venv/lib/python3.12/site-packages/starlette/testclient.py:37: DeprecationWarning: The anyio.abc.BlockingPortal alias is deprecated, use anyio.from_thread.BlockingPortal instead.
    _PortalFactoryType = typing.Callable[[], typing.ContextManager[anyio.abc.BlockingPortal]]

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
--- generated xml file: /workspace/work/w08-evidence/manager-integration.xml ---
=========================== short test summary info ============================
ERROR tests/dashboard/test_w06_integration_specification.py
ERROR tests/dashboard/test_visualization_export_service_integration_specification.py
!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!!
1 warning, 2 errors in 0.50s
~~~~

## `manager-smoke.log`

~~~~text
C1 passed: pinned inputs and rendered file-backed-secret configuration.
Refusing smoke run: expected Docker Engine 29.10.1 and Compose 5.8.1.
~~~~

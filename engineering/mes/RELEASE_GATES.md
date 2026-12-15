# Release gates — MES L3

Every gate begins NOT RUN. No self-certification. Applicable controls require genuine evidence bound to immutable artifact digest and trusted CI. N/A only where policy permits and with approved rationale and evidence.

- [ ] accessibility
- [ ] architecture
- [ ] asvs_mapping
- [ ] code_quality
- [ ] database_migrations
- [ ] deployment
- [ ] fault_recovery
- [ ] independent_assurance
- [ ] independent_pentest
- [ ] independent_review
- [ ] load_soak
- [ ] operations
- [ ] performance
- [ ] privacy
- [ ] privileged_mfa
- [ ] recovery
- [ ] review
- [ ] sector_assessment
- [ ] security_scans
- [ ] signed_provenance
- [ ] staging_dast
- [ ] supply_chain
- [ ] tenant_authorization
- [ ] tests
- [ ] threat_model

Coverage defaults: 95% maintained code; 90% changed lines. Review risk-driven branch tests and exclusions. Zero unresolved critical/high findings by default, per MES exception policy. Define measured latency and capacity budgets; no generic benchmark proves production readiness.

Run the copied evidence verifier with --expected-level 3 and actual artifact digest; validate real CI reports and human approvals separately. A pass of the verifier alone is not release approval.

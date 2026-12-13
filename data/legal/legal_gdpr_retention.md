# GDPR Data Retention and Deletion Policy

## Retention Schedule

| Data Category | Retention Period | Deletion Method |
| --- | --- | --- |
| Customer Account Data | Active + 30 days post-churn | Hard delete + KMS shred |
| Application Audit Logs | 365 days | Automated S3 lifecycle |
| Candidate Resumes | 24 months | ATS purge |

## DSAR SLA

Data Subject Access Requests (DSAR) and right-to-erasure requests must be fulfilled within 30 calendar days.

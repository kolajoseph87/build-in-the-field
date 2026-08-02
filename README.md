# Build in the Field

**100 Secure AI, Cloud, and Data Engineering Projects**

*A hands-on portfolio program for forward-deployed engineers*

## About the program

Build in the Field is a practical engineering program built around 100 realistic projects. Each project combines technical implementation, cybersecurity, cloud deployment, automated testing, operational evidence, and clear documentation.

The projects are designed for forward-deployed engineers, security engineers, cloud engineers, data engineers, AI engineers, DevSecOps teams, students, and technical instructors.

## What each project includes

- A realistic business problem
- Clear architecture and trust boundaries
- Working source code
- Positive and negative automated tests
- Threat modeling
- Secure configuration
- CI/CD security checks
- Cloud deployment guidance
- Monitoring and audit evidence
- Troubleshooting instructions
- Cost and teardown controls
- Documentation suitable for GitHub and team training

## Project catalog

| Project | Title | Focus | Status |
|---:|---|---|---|
| [001](projects/project-001-secure-csv-parquet-pipeline/) | Secure CSV-to-Parquet Pipeline | Secure data ingestion, validation, quarantine, Parquet, CI/CD, and Azure | Local version complete; live Azure deployment next |

Additional projects will be added as they are built, tested, reviewed, and documented.

## Project 001

Project 001 builds a secure healthcare CSV-to-Parquet pipeline for the fictional Northstar Health Systems organization.

It demonstrates:

- untrusted CSV validation;
- exact schema enforcement;
- header normalization and collision detection;
- invalid-record quarantine;
- partitioned Parquet output;
- SHA-256 checksums;
- concurrent duplicate protection;
- privacy-safe audit evidence;
- automated security tests;
- GitHub Actions validation;
- preparation for a live non-production Azure deployment.

[Open Project 001](projects/project-001-secure-csv-parquet-pipeline/)

## Repository structure

```text
build-in-the-field/
├── .github/workflows/
├── projects/
│   └── project-001-secure-csv-parquet-pipeline/
├── README.md
└── STUDY-GUIDE.md
```

`STUDY-GUIDE.md` will be added as the program grows.

## Security principles

Every project follows these core rules:

- Treat external input as untrusted.
- Deny unsafe behavior by default.
- Fail closed when a security decision cannot be made.
- Use least privilege.
- Prefer temporary identity-based access over stored credentials.
- Keep secrets, PHI, PII, and production data out of Git.
- Use synthetic data for educational testing.
- Separate local validation from live cloud validation.
- Record privacy-safe evidence.
- Verify teardown and post-lab cost.
- Never describe a successful lab as production authorization or compliance certification.

## Current status

Project 001 has passed 12 local automated tests. No Azure resources have been deployed yet. The next stage will deploy and validate the pipeline in an approved non-production Azure subscription.

## Safety notice

This repository is for education and controlled portfolio development. Use synthetic data only. Review infrastructure changes and estimated costs before deploying any cloud resource.

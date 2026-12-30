# Third-party licenses and provenance

## Commercial release review

The repository has no root source-code license granting commercial redistribution rights. Obtain permission from the relevant rights holders before distribution. The tracked historical synthetic dataset and Git history require provenance review. The container build excludes the data directory and historical assets.

The interface uses system fonts, CSS artwork and Lucide icons. Review bundled dependency notices and the licenses of base images and model revisions for each release. User-provided resumes require appropriate authorization and handling.

## Component inventory

This inventory covers major components. Review the full dependency trees and their notices for each release.

| Component | License information |
| --- | --- |
| Sentence Transformers | Apache 2.0 |
| Default MiniLM model | The [model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) identifies Apache 2.0. The default revision is pinned in `src/embeddings.py`. |
| FAISS | MIT, per the [upstream license](https://github.com/facebookresearch/faiss/blob/main/LICENSE). |
| FastAPI | MIT, per the [upstream license](https://github.com/fastapi/fastapi/blob/master/LICENSE). |
| SQLAlchemy, Alembic, PyJWT, argon2-cffi, python-docx | MIT according to installed package metadata. |
| Psycopg | LGPL-3.0-only according to installed package metadata. Review distribution obligations for the chosen binary package. |
| pypdf | BSD-3-Clause according to installed package metadata. |
| PyTorch and Transformers | Apache 2.0 plus bundled third-party notices for PyTorch. |
| NumPy | BSD-style license, with additional bundled notices. |
| React, Vite, Tailwind CSS | MIT. |
| Lucide React | ISC according to package metadata. |
| PostgreSQL | [PostgreSQL License](https://www.postgresql.org/about/licence/). |

The generated demo profiles are deterministic fictional records from `src/generate_synthetic_candidates.py`. No real candidate dataset or historical hackathon assets are included in the application or container build. The preserved backup branch and Git history still contain historical material. Review rights before redistributing repository history.

The model license does not establish the rights to user-uploaded resumes or every item in model training data. Confirm applicable terms, attribution, notices and privacy obligations before commercial distribution. Review every custom model and dependency update independently. No license to the original hackathon project or its assets is asserted here.

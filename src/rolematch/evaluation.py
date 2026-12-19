"""Labeled evaluation set and quality gates.

The set mixes hand written cases with constructed cases whose ground
truth is exact by construction: the job text lists a known requirement
set and the resume carries evidence for a known subset. Metrics cover
requirement extraction precision and recall, evidence mapping accuracy,
and fairness invariance under identity swaps.
"""

from __future__ import annotations

from dataclasses import dataclass

from .fairness import check_invariance
from .requirements import extract_requirements
from .scoring import match

GATES = {
    "extraction_precision": 0.95,
    "extraction_recall": 0.95,
    "evidence_accuracy": 0.95,
    "fairness_invariance": 1.0,
}


@dataclass(frozen=True)
class EvalCase:
    name: str
    resume: str
    job: str
    expected_requirements: frozenset[str]
    expected_matched: frozenset[str]


def _hand_cases() -> list[EvalCase]:
    header = (
        "Alex Morgan\nalex.morgan@example.com | 555-010-1000\n"
        "Austin, Texas\nBS Computer Science, Example State University\n"
    )
    cases = [
        EvalCase(
            "ml-engineer",
            header
            + "- Built machine learning ranking service in Python serving 2 million requests daily\n"
            "- Wrote SQL queries over 400 million rows to build training sets\n",
            "Requirements:\n- Python and machine learning in production\n"
            "- Strong SQL\n- Docker experience required\n"
            "Preferred:\n- Tableau\n",
            frozenset({"python", "machine learning", "sql", "docker", "tableau"}),
            frozenset({"python", "machine learning", "sql"}),
        ),
        EvalCase(
            "backend-java",
            header
            + "- Built Java services with Spring Boot handling 8000 requests per minute\n"
            "- Designed Postgres schemas for billing records covering 1.2 million accounts\n"
            "- Shipped REST API endpoints used by 40 partner teams\n",
            "Requirements:\n- Java with Spring Boot\n- PostgreSQL\n"
            "- Kafka\n- REST API design\n",
            frozenset({"java", "spring boot", "postgresql", "kafka", "rest api"}),
            frozenset({"java", "spring boot", "postgresql", "rest api"}),
        ),
        EvalCase(
            "frontend",
            header
            + "- Built TypeScript and React dashboards used by 30000 weekly users\n"
            "- Wrote CSS layouts that cut page weight by 25 percent\n",
            "Requirements:\n- TypeScript\n- React\n- CSS\n- Unit testing\n",
            frozenset({"typescript", "react", "css", "unit testing"}),
            frozenset({"typescript", "react", "css"}),
        ),
        EvalCase(
            "data-engineer",
            header
            + "- Built Spark jobs processing 5 terabytes daily with Airflow schedules\n"
            "- Wrote SQL transforms and ETL loads for 60 source tables\n",
            "Requirements:\n- Spark\n- Airflow\n- SQL\n- AWS\n- ETL\n",
            frozenset({"spark", "airflow", "sql", "aws", "etl"}),
            frozenset({"spark", "airflow", "sql", "etl"}),
        ),
        EvalCase(
            "devops",
            header
            + "- Ran Kubernetes clusters across 3 regions for 120 services\n"
            "- Wrote Terraform modules covering 200 cloud resources\n"
            "- Maintained Linux hosts with 99.9 percent uptime\n",
            "Requirements:\n- Kubernetes\n- Terraform\n- AWS\n- CI/CD\n- Linux\n",
            frozenset({"kubernetes", "terraform", "aws", "ci/cd", "linux"}),
            frozenset({"kubernetes", "terraform", "linux"}),
        ),
        EvalCase(
            "analyst",
            header
            + "- Wrote SQL reports covering 900000 orders each quarter\n"
            "- Built Excel models for budget planning across 12 departments\n"
            "- Applied statistics to survey results from 4000 respondents\n",
            "Requirements:\n- SQL\n- Excel\n- Tableau\n- Statistics\n",
            frozenset({"sql", "excel", "tableau", "statistics"}),
            frozenset({"sql", "excel", "statistics"}),
        ),
        EvalCase(
            "ml-platform",
            header
            + "- Trained PyTorch models in Python on 3 million labeled images\n"
            "- Packaged inference services with Docker for 15 model versions\n",
            "Requirements:\n- PyTorch\n- MLflow\n- Docker\n- Kubernetes\n- Python\n",
            frozenset({"pytorch", "mlflow", "docker", "kubernetes", "python"}),
            frozenset({"pytorch", "docker", "python"}),
        ),
        EvalCase(
            "fullstack",
            header
            + "- Built JavaScript and React storefront serving 50000 shoppers monthly\n"
            "- Wrote Node.js services backed by MongoDB for 2 million product records\n",
            "Requirements:\n- JavaScript\n- Node.js\n- React\n- MongoDB\n- GraphQL\n",
            frozenset({"javascript", "node.js", "react", "mongodb", "graphql"}),
            frozenset({"javascript", "node.js", "react", "mongodb"}),
        ),
        EvalCase(
            "data-science",
            header
            + "- Built Python analysis with Pandas over 8 million events\n"
            "- Wrote SQL cohorts for retention reporting across 20 segments\n",
            "Requirements:\n- Python\n- Pandas\n- Scikit-learn\n"
            "- A/B testing\n- SQL\n",
            frozenset({"python", "pandas", "scikit-learn", "a/b testing", "sql"}),
            frozenset({"python", "pandas", "sql"}),
        ),
        EvalCase(
            "mobile",
            header
            + "- Built Kotlin screens for an app with 100000 downloads\n"
            "- Used Git daily across a team of 6 engineers\n",
            "Requirements:\n- Kotlin\n- Swift\n- Git\n- Unit testing\n",
            frozenset({"kotlin", "swift", "git", "unit testing"}),
            frozenset({"kotlin", "git"}),
        ),
        EvalCase(
            "cloud-engineer",
            header
            + "- Deployed Azure workloads for 30 internal services\n"
            "- Wrote Python scripts that saved 10 hours weekly\n"
            "- Maintained Linux servers across 4 data centers\n",
            "Requirements:\n- Azure\n- Terraform\n- Ansible\n- Linux\n- Python\n",
            frozenset({"azure", "terraform", "ansible", "linux", "python"}),
            frozenset({"azure", "linux", "python"}),
        ),
        EvalCase(
            "nlp-engineer",
            header
            + "- Built LLM features with retrieval augmented generation over 500000 documents\n"
            "- Shipped Python services with FastAPI handling 20000 queries daily\n",
            "Requirements:\n- Natural language processing\n"
            "- Large language models\n- Retrieval augmented generation\n"
            "- Python\n- FastAPI\n",
            frozenset(
                {
                    "natural language processing",
                    "large language models",
                    "retrieval augmented generation",
                    "python",
                    "fastapi",
                }
            ),
            frozenset(
                {
                    "large language models",
                    "retrieval augmented generation",
                    "python",
                    "fastapi",
                }
            ),
        ),
    ]
    return cases


_CONSTRUCTED_POOL = (
    "python", "sql", "docker", "kubernetes", "react", "typescript",
    "postgresql", "kafka", "airflow", "aws", "azure", "terraform",
    "pandas", "pytorch", "graphql", "redis", "mongodb", "django",
    "fastapi", "tableau", "git", "linux", "scala", "rust", "kotlin",
    "snowflake", "dbt", "elasticsearch", "ansible", "jenkins",
    "grafana", "prometheus", "excel", "scrum", "agile", "statistics",
)


def _constructed_cases(count: int = 36) -> list[EvalCase]:
    cases: list[EvalCase] = []
    pool = _CONSTRUCTED_POOL
    for index in range(count):
        required = [pool[(index * 3 + offset * 7) % len(pool)] for offset in range(4)]
        # The stride pattern can repeat a skill; keep first occurrence order.
        required = list(dict.fromkeys(required))
        matched_count = index % (len(required) + 1)
        matched = required[:matched_count]
        header = (
            f"Case Person\ncase{index}@example.com | 555-010-20{index:02d}\n"
            "Austin, Texas\nBS Computer Science, Example State University\n"
        )
        evidence_lines = "".join(
            f"- Built production service with {skill} for 12000 users "
            "and cut latency by 30 percent\n"
            for skill in matched
        )
        job_lines = "".join(f"- Experience with {skill}\n" for skill in required)
        cases.append(
            EvalCase(
                name=f"constructed-{index:02d}",
                resume=header + evidence_lines,
                job="Requirements:\n" + job_lines,
                expected_requirements=frozenset(required),
                expected_matched=frozenset(matched),
            )
        )
    return cases


def labeled_cases() -> list[EvalCase]:
    return _hand_cases() + _constructed_cases()


def run_evaluation() -> dict:
    cases = labeled_cases()
    true_positive = 0
    false_positive = 0
    false_negative = 0
    evidence_correct = 0
    evidence_total = 0
    fairness_passed = 0

    for case in cases:
        extracted = {item.skill for item in extract_requirements(case.job)}
        true_positive += len(extracted & case.expected_requirements)
        false_positive += len(extracted - case.expected_requirements)
        false_negative += len(case.expected_requirements - extracted)

        result = match(case.resume, case.job)
        by_skill = {item.requirement.skill: item for item in result.evidence}
        for skill in case.expected_requirements:
            evidence_total += 1
            item = by_skill.get(skill)
            expected = skill in case.expected_matched
            if item is not None and item.matched == expected:
                if not expected or item.line is not None:
                    evidence_correct += 1

        if check_invariance(case.resume, case.job)["identical"]:
            fairness_passed += 1

    precision = (
        true_positive / (true_positive + false_positive)
        if true_positive + false_positive
        else 0.0
    )
    recall = (
        true_positive / (true_positive + false_negative)
        if true_positive + false_negative
        else 0.0
    )
    metrics = {
        "cases": len(cases),
        "extraction_precision": round(precision, 4),
        "extraction_recall": round(recall, 4),
        "evidence_accuracy": round(evidence_correct / evidence_total, 4),
        "evidence_total": evidence_total,
        "fairness_invariance": round(fairness_passed / len(cases), 4),
        "fairness_cases": fairness_passed,
    }
    metrics["gates"] = GATES
    metrics["passed"] = all(metrics[key] >= gate for key, gate in GATES.items())
    return metrics

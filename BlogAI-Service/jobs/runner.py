import sys
import argparse
from typing import Dict, Type
from jobs.base import BaseJob
from jobs.discover_topics import DiscoverTopicsJob
from jobs.research_topic import ResearchTopicJob
from jobs.generate_article import GenerateArticleJob

# Central registry of available jobs
JOBS_REGISTRY: Dict[str, Type[BaseJob]] = {
    "discover_topics": DiscoverTopicsJob,
    "research_topic": ResearchTopicJob,
    "generate_article": GenerateArticleJob,
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print("Usage: python -m jobs.runner <job_name> [job_options...]\n")
        print("Universal CLI runner for BlogAI-Service background jobs.\n")
        print("Available jobs:")
        for name, job_cls in JOBS_REGISTRY.items():
            job_inst = job_cls()
            print(f"  * {name:20s} - {job_inst.description}")
        print("\nTo see options for a specific job:")
        print("  python -m jobs.runner <job_name> --help\n")
        sys.exit(0)

    job_name = sys.argv[1]
    job_cls = JOBS_REGISTRY.get(job_name)
    if not job_cls:
        print(f"Error: Unknown job '{job_name}'.")
        print("Available jobs:", ", ".join(JOBS_REGISTRY.keys()))
        sys.exit(1)

    # Delegate remaining arguments to the target job
    job_cls.cli(args_list=sys.argv[2:])


if __name__ == "__main__":
    main()

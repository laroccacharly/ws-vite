from __future__ import annotations

import argparse
import json
import subprocess
import sys

GCP_REGION = "us-east1"
CLOUD_RUN_SERVICE = "ws-fastapi-server"


def run_gcloud_command(*args: str) -> int:
    completed = subprocess.run(["gcloud", *args], check=False)
    return completed.returncode


def read_gcloud_stdout(*args: str) -> str:
    completed = subprocess.run(
        ["gcloud", *args],
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        stderr = completed.stderr.strip()
        if stderr:
            print(stderr, file=sys.stderr)
        return ""

    return completed.stdout.strip()


def read_gcloud_json(*args: str) -> object:
    output = read_gcloud_stdout(*args)
    if not output:
        raise RuntimeError("gcloud did not return any data.")

    try:
        return json.loads(output)
    except json.JSONDecodeError as exc:
        raise RuntimeError("gcloud returned invalid JSON.") from exc


def get_active_project() -> str:
    project = read_gcloud_stdout("config", "get-value", "project")
    if not project or project == "(unset)":
        raise RuntimeError("No active gcloud project is configured.")

    return project


def get_cloud_run_repo() -> str:
    repo = read_gcloud_stdout(
        "artifacts",
        "repositories",
        "list",
        "--location",
        GCP_REGION,
        "--filter",
        'format=DOCKER AND description="Cloud Run Source Deployments"',
        "--format",
        "value(name)",
    )
    if not repo:
        raise RuntimeError(
            "Could not find a Cloud Run source-deploy Artifact Registry repository."
        )

    return repo.splitlines()[0]


def get_cloud_run_image() -> str:
    project = get_active_project()
    repo = get_cloud_run_repo()
    return f"{GCP_REGION}-docker.pkg.dev/{project}/{repo}/{CLOUD_RUN_SERVICE}"


def deploy_command(_args: argparse.Namespace) -> int:
    return run_gcloud_command(
        "run",
        "deploy",
        CLOUD_RUN_SERVICE,
        "--source",
        "server",
        "--region",
        GCP_REGION,
        "--allow-unauthenticated",
    )


def shutdown_command(_args: argparse.Namespace) -> int:
    return run_gcloud_command(
        "run",
        "services",
        "delete",
        CLOUD_RUN_SERVICE,
        "--region",
        GCP_REGION,
    )


def list_images_command(_args: argparse.Namespace) -> int:
    image = get_cloud_run_image()
    return run_gcloud_command(
        "artifacts",
        "docker",
        "images",
        "list",
        image,
        "--include-tags",
    )


def image_cleanup_command(_args: argparse.Namespace) -> int:
    image = get_cloud_run_image()
    return run_gcloud_command(
        "artifacts",
        "docker",
        "images",
        "delete",
        image,
        "--delete-tags",
        "--quiet",
    )


def get_condition_status(conditions: list[dict[str, object]], condition_type: str) -> str:
    for condition in conditions:
        if condition.get("type") != condition_type:
            continue

        return str(condition.get("status", "Unknown"))

    return "Unknown"


def status_command(_args: argparse.Namespace) -> int:
    services = read_gcloud_json(
        "run",
        "services",
        "list",
        "--region",
        GCP_REGION,
        "--filter",
        f"metadata.name={CLOUD_RUN_SERVICE}",
        "--format",
        "json",
    )
    if not isinstance(services, list):
        raise RuntimeError("Unexpected response while listing Cloud Run services.")

    if not services:
        print(f"Service {CLOUD_RUN_SERVICE!r} is not deployed in {GCP_REGION}.")
        return 0

    service = read_gcloud_json(
        "run",
        "services",
        "describe",
        CLOUD_RUN_SERVICE,
        "--region",
        GCP_REGION,
        "--format",
        "json",
    )
    if not isinstance(service, dict):
        raise RuntimeError("Unexpected response while describing the Cloud Run service.")

    metadata = service.get("metadata", {})
    status = service.get("status", {})
    conditions = status.get("conditions", [])
    traffic = status.get("traffic", [])

    if not isinstance(metadata, dict):
        raise RuntimeError("Cloud Run service metadata is missing.")
    if not isinstance(status, dict):
        raise RuntimeError("Cloud Run service status is missing.")
    if not isinstance(conditions, list):
        raise RuntimeError("Cloud Run service conditions are missing.")
    if not isinstance(traffic, list):
        raise RuntimeError("Cloud Run traffic data is missing.")

    ready_status = get_condition_status(conditions, "Ready")
    config_status = get_condition_status(conditions, "ConfigurationsReady")
    routes_status = get_condition_status(conditions, "RoutesReady")

    print(f"Service: {CLOUD_RUN_SERVICE}")
    print(f"Region: {GCP_REGION}")
    print(f"Ready: {ready_status}")
    print(f"ConfigurationsReady: {config_status}")
    print(f"RoutesReady: {routes_status}")
    print(f"URL: {status.get('url', 'Unknown')}")
    print(f"Latest Ready Revision: {status.get('latestReadyRevisionName', 'Unknown')}")
    print(f"Observed Generation: {status.get('observedGeneration', 'Unknown')}")

    if not traffic:
        return 0

    print("Traffic:")
    for target in traffic:
        if not isinstance(target, dict):
            continue

        percent = target.get("percent", 0)
        revision = target.get("revisionName", "latest")
        print(f"  {percent}% -> {revision}")

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Project CLI helpers.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    deploy_parser = subparsers.add_parser("deploy", help="Deploy Cloud Run service.")
    deploy_parser.set_defaults(func=deploy_command)

    shutdown_parser = subparsers.add_parser(
        "shut-down", help="Delete the Cloud Run service."
    )
    shutdown_parser.set_defaults(func=shutdown_command)

    list_images_parser = subparsers.add_parser(
        "list-images", help="List Cloud Run deployment images."
    )
    list_images_parser.set_defaults(func=list_images_command)

    image_cleanup_parser = subparsers.add_parser(
        "image-clean-up", help="Delete Cloud Run deployment images."
    )
    image_cleanup_parser.set_defaults(func=image_cleanup_command)

    status_parser = subparsers.add_parser(
        "status", help="Show Cloud Run service health."
    )
    status_parser.set_defaults(func=status_command)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        return args.func(args)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

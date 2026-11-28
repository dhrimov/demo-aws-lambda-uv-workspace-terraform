# demo-aws-lambda-uv-workspace-terraform

This is a small, end-to-end example of several Python Lambdas in one uv workspace. They share a local library and one `uv.lock`. A GitHub Action packages each Lambda into its own arm64 zip, and Terraform deploys them.

I wrote about this layout on my blog: [Package Several Python AWS Lambdas from One uv Workspace](https://dhrimov.dev/blog/uv-workspace-aws-lambda-packaging). This README is the short version, enough to get the Lambdas deployed. The post compares the workspace layouts and explains when a virtual root with the Lambdas as members fits.

This repo builds on my earlier posts:

- [Deploy a Python Lambda on AWS with uv and Terraform](https://dhrimov.dev/blog/deploy-python-lambda-uv-terraform): one Lambda, packaged with uv and deployed with Terraform.
- [Packaging Python Lambdas with uv and package-python-function](https://dhrimov.dev/blog/python-lambda-packaging-uv-package-python-function): reproducible builds and the 250 MB Lambda size limit.
- [A GitHub Action to Package Python AWS Lambdas with uv](https://dhrimov.dev/blog/github-action-package-python-aws-lambda-uv): the packaging script as a GitHub Action, [Package Python Lambda](https://github.com/marketplace/actions/package-python-lambda). This repo uses the action's support for uv workspace members, added in v1.3.0.

If you have one main Lambda and the other members are helper libraries, check out the companion repo, [demo-aws-lambda-uv-workspace-root-terraform](https://github.com/dhrimov/demo-aws-lambda-uv-workspace-root-terraform). There, the Lambda is the workspace root.

## What it does

The workspace root is virtual - its `pyproject.toml` has `[tool.uv.workspace]` and no `[project]`, so the root itself is never built or deployed. It has three members:

- `common`, a shared library. It has `ToolResponse`, the response shape both Lambdas return (`ok`, `data`, `errors`), and `get_logger()`, which returns an aws-lambda-powertools `Logger`.
- `lambda_insights`, a Lambda with the tool `get_function_summary`. It returns a fixed summary of a function and formats the memory and age with `humanize`. It is the only member that depends on `humanize`.
- `log_insights`, a Lambda with the tool `search_logs`. It returns a few fixed log lines that match a query.

Both Lambdas parse their event into a pydantic model. If the event is valid, the Lambda returns `ok: true` with the data. If it is not, the Lambda returns `ok: false` with one `"<field>: <message>"` string per error - it does not raise. Each call logs one JSON line with the Lambda context keys.

You may notice that the event is just the tool arguments. That's what an Amazon Bedrock AgentCore Gateway sends to a Lambda target, so you can also use this repo as a skeleton for agent tools.

## Layout

Here is how the repo is laid out:

```text
pyproject.toml, uv.lock    virtual workspace root: members, dev group, pytest settings, one lock
libs/common/               shared library, with its own tests/
lambdas/lambda_insights/   Lambda: get_function_summary, with its own tests/
lambdas/log_insights/      Lambda: search_logs, with its own tests/
terraform/                 infrastructure (one module per Lambda, IAM roles, log groups)
.github/workflows/         CI: runs the tests, then packages each Lambda with package-python-lambda-gha
```

You can run all tests from the root:

```bash
uv run --all-packages pytest
```

## Packaging in CI

The workflow in [.github/workflows/package.yml](./.github/workflows/package.yml) runs on every pull request and every push to `main`. You can also run it by hand from the Actions tab.

First, the `test` job runs the tests of all members. Next, the `package` job runs, but only after the tests pass. It uses a matrix with one job per Lambda, running in parallel. Each job packages its member with [dhrimov/package-python-lambda-gha](https://github.com/dhrimov/package-python-lambda-gha) (`input-path: lambdas/<name>`) and uploads the zip as a workflow artifact.

To add a Lambda, add a member under `lambdas/` and add its directory name to the `lambda` list in the matrix.

Be aware that the workflow does not deploy.

## Prerequisites

First things first, here is what you need:

- An AWS account, with credentials configured locally.
- Terraform CLI, version 1.10 or newer.
- uv installed. It manages Python for you, so you don't need a separate Python.
- jq installed, if you package locally.
- The GitHub CLI, if you download the zips from CI.
- A network connection on the first run. Packaging uses [package-python-function](https://github.com/BrandonLWhite/package-python-function). The build script fetches it with `uvx`, so you don't have to install it.

## Deploy

There are two ways to get the zips into `terraform/`.

The first one is to download them from a CI run. The artifact names are `<zip name>-<platform>-py<python version>`:

```bash
gh run download <run-id> -n lambda_insights-aarch64-manylinux2014-py3.13 -D terraform
gh run download <run-id> -n log_insights-aarch64-manylinux2014-py3.13 -D terraform
```

The second one is to package them locally with the action's `build.sh`, one Lambda at a time:

```bash
git clone https://github.com/dhrimov/package-python-lambda-gha ../package-python-lambda-gha

for lambda in lambdas/*/; do
  ../package-python-lambda-gha/build.sh --input "$lambda" --output terraform --python 3.13 --platform aarch64-manylinux2014
done
```

Now, run Terraform and call the Lambdas:

```bash
cd terraform
terraform init
terraform plan
terraform apply

aws lambda invoke --region eu-central-1 --function-name lambda-insights \
  --cli-binary-format raw-in-base64-out \
  --payload '{"function_name": "demo"}' /tmp/lambda-insights.json && cat /tmp/lambda-insights.json
```

When you're done, run `terraform destroy` from the `terraform/` directory to tear everything down.

> [!WARNING]
> The architecture and the runtime are pinned in two places, and they have to agree. If you move off arm64 or off Python 3.13, change both before you deploy:
>
> - `platform` and `python-version` in [.github/workflows/package.yml](./.github/workflows/package.yml) (or `--platform` and `--python` when you run `build.sh` locally)
> - `architectures` and `runtime` in [terraform/lambda-insights.tf](./terraform/lambda-insights.tf) and [terraform/log-insights.tf](./terraform/log-insights.tf)
>
> If these drift apart, you will ship a Lambda whose code was built for one architecture or Python version but is configured to run on another, and it will fail at runtime.

Each zip is named after its member's distribution name, so this repo produces `terraform/lambda_insights.zip` and `terraform/log_insights.zip`.

## Results

### Each zip has its own Lambda, `common` and the arm64 build of pydantic-core

```console
$ unzip -l terraform/lambda_insights.zip | grep -E ' (common|lambda_insights|log_insights)/|humanize/__init__|_pydantic_core\.cpython'
        0  01-01-1980 00:00   common/__init__.py
      175  01-01-1980 00:00   common/logging.py
      629  01-01-1980 00:00   common/response.py
     1072  01-01-1980 00:00   humanize/__init__.py
        0  01-01-1980 00:00   lambda_insights/__init__.py
     1509  01-01-1980 00:00   lambda_insights/main.py
  4548720  01-01-1980 00:00   pydantic_core/_pydantic_core.cpython-313-aarch64-linux-gnu.so

$ unzip -l terraform/log_insights.zip | grep -E ' (common|lambda_insights|log_insights)/|humanize/__init__|_pydantic_core\.cpython'
        0  01-01-1980 00:00   common/__init__.py
      175  01-01-1980 00:00   common/logging.py
      629  01-01-1980 00:00   common/response.py
        0  01-01-1980 00:00   log_insights/__init__.py
     1780  01-01-1980 00:00   log_insights/main.py
  4548720  01-01-1980 00:00   pydantic_core/_pydantic_core.cpython-313-aarch64-linux-gnu.so
```

Notice that `humanize` is only in `lambda_insights.zip`, and neither zip has the other Lambda's code. Neither has `tests/` either:

```console
$ unzip -l terraform/log_insights.zip | grep -c humanize
0
$ for zip in terraform/*.zip; do unzip -l "$zip"; done | grep -cE ' (tests|libs|lambdas)/'
0
```

### Tricky or not-so-obvious things

> [!WARNING]
> uv does not isolate imports between members in the workspace venv. Say `log_insights` imports `humanize`, which only `lambda_insights` declares - the tests still pass. Only the zip or an invoke shows the mistake. Declare every package a member imports in that member's `pyproject.toml`.

- The action's `input-path` must point at a member, such as `lambdas/log_insights`, not at the virtual root. If you point it at the root, the build fails late with an unclear error: `Multiple top-level packages discovered in a flat-layout`.
- There is one `uv.lock` for the whole workspace, so each package has one version across all members. If two Lambdas need versions that conflict, they do not fit in one workspace.
- Be mindful that Terraform reads the zips on every plan and apply, so package before you plan. A stale zip in `terraform/` will plan and apply without complaint.
- The build for each Lambda runs in `<member>/build`. That directory is deleted before and after every build.
- The region, function names and environment variables live in the Terraform files - change them there.

> [!NOTE]
> This repo uses local Terraform state. That's fine for a demo, but for anything shared or in production, use a remote backend with state locking.

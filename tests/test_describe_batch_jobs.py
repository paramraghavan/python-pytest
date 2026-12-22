"""
Use case 2: test retries with botocore.stub.Stubber.

The stub gives back the answers in the order in which they were added.
"""
import botocore
import pytest

from utils.boto3_utils import describe_batch_jobs

JOB_ID = "11111111-2222-3333-4444-555555555555"


def test_busy_twice_then_succeeds(batch, batch_stub):
    response = {
        "jobs": [
            {
                "jobName": "job_name",
                "jobId": JOB_ID,
                "jobQueue": "job_queue",
                "jobDefinition": "job_definition",
                "startedAt": 123,
                "status": "SUCCEEDED",
            }
        ]
    }
    batch_stub.add_client_error("describe_jobs", service_error_code="ThrottlingException")
    batch_stub.add_client_error("describe_jobs", service_error_code="TooManyRequestsException")
    batch_stub.add_response("describe_jobs", response, expected_params={"jobs": [JOB_ID]})

    result = describe_batch_jobs(batch, JOB_ID, retries=3, backoff=0)   # backoff=0: don't wait

    assert result["jobs"][0]["status"] == "SUCCEEDED"


def test_other_errors_are_not_repeated(batch, batch_stub):
    batch_stub.add_client_error("describe_jobs", service_error_code="AccessDeniedException")

    with pytest.raises(botocore.exceptions.ClientError, match="AccessDenied"):
        describe_batch_jobs(batch, JOB_ID, retries=3, backoff=0)

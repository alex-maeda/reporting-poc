import boto3
import json
from botocore.exceptions import ClientError
from src.config.settings import AWS_REGION, S3_BUCKET_NAME, BEDROCK_MODEL_ID
from src.utils.logging_config import logger

class BedrockClient:
    def __init__(self):
        self.bedrock_runtime_client = boto3.client("bedrock-runtime", region_name=AWS_REGION)
        self.model_id = BEDROCK_MODEL_ID

    def invoke_model(self, messages: list, max_tokens: int = 4096, temperature: float = 0.2) -> str:
        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": messages
        })

        try:
            response = self.bedrock_runtime_client.invoke_model(
                modelId=self.model_id,
                body=body,
                contentType="application/json",
                accept="application/json"
            )
            response_body = json.loads(response.get("body").read())
            return response_body["content"][0]["text"].strip()
        except Exception as e:
            logger.error(f"Bedrock error: {e}")
            raise

class S3Client:
    def __init__(self):
        self.s3_client = boto3.client("s3", region_name=AWS_REGION)
        self.bucket_name = S3_BUCKET_NAME

    def get_object(self, key: str):
        return self.s3_client.get_object(Bucket=self.bucket_name, Key=key)

    def put_object(self, key: str, body: bytes, content_type="text/plain"):
        return self.s3_client.put_object(
            Bucket=self.bucket_name, 
            Key=key, 
            Body=body, 
            ContentType=content_type
        )

    def list_objects(self, prefix: str):
        return self.s3_client.list_objects_v2(Bucket=self.bucket_name, Prefix=prefix)

# Global instances
bedrock_client = BedrockClient()
s3_client = S3Client()
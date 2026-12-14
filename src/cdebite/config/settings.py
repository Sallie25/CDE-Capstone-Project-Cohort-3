"""Configuration models for the CDEBite data platform."""

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class CDEBiteBaseSettings(BaseSettings):
    """Shared configuration for application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        str_strip_whitespace=True,
        hide_input_in_errors=True,
    )


class PipelineSettings(CDEBiteBaseSettings):
    """General pipeline execution configuration"""

    app_env: Literal["development", "staging", "testing", "production"] = Field(
        default="development", description="Runtime environment for the pipeline"
    )

    log_level: Literal["INFO", "DEBUG", "ERROR", "WARNING", "CRITICAL"] = Field(
        default="INFO", description="Logging verbosity level."
    )

    extract_batch_size: int = Field(
        default=10000,
        gt=0,
        description="Number of records fetched per extraction batch.",
    )
    parquet_compression: Literal["snappy", "gzip", "zstd"] = Field(
        default="snappy",
        description="Compression codec used when writing Parquet files.",
    )


class AWSSourceSettings(CDEBiteBaseSettings):
    """Configuration for CDEBite-owned AWS resources."""

    aws_source_profile: str = Field(
        min_length=1, description="AWS CLI profile name for CDEBite source account"
    )

    aws_source_region: str = Field(
        min_length=1, description="AWS region where the source resources are located."
    )

    ssm_supabase_param_name: str = Field(
        min_length=1,
        description="AWS SSM Parameter store path containing supabase database credentials",
    )

    source_s3_bucket: str = Field(
        min_length=1,
        description="Name of the source s3 bucket to extract raw files from.",
    )


class AWSTargetSettings(CDEBiteBaseSettings):
    """Configuration for personal AWS resources."""

    aws_target_profile: str = Field(
        min_length=1,
        description="AWS CLI profile name for your personal destination account.",
    )

    aws_target_region: str = Field(
        min_length=1,
        description="AWS region where your destination resources are located.",
    )

    raw_s3_bucket: str = Field(
        min_length=1,
        description="Name of your personal destination S3 bucket for raw data.",
    )


class GoogleSettings(CDEBiteBaseSettings):
    """Configuration for Google Sheets extraction."""

    google_application_credentials: Path = Field(
        default=Path("secrets/google-service-account.json"),
        description="Path to the Google service account JSON credentials file.",
    )


def validate_non_whitespace_secret(value: SecretStr) -> SecretStr:
    """Reject whitespace-only passphrases without modifying valid passphrases."""
    if value.get_secret_value().strip() == "":
        raise ValueError("Passphrase cannot be empty or whitespace only.")
    return value


class SnowflakeSettings(CDEBiteBaseSettings):
    """Configuration for Snowflake warehouse operations."""

    snowflake_account: str = Field(
        min_length=1,
        description="Snowflake account identifier.",
    )
    snowflake_user: str = Field(
        min_length=1,
        description="Snowflake username for authentication.",
    )
    snowflake_private_key_path: Path = Field(
        default=Path("secrets/snowflake-key.p8"),
        description="Path to the Snowflake private key (.p8) file.",
    )
    snowflake_private_key_passphrase: SecretStr = Field(
        min_length=1,
        description="Passphrase for the encrypted Snowflake private key.",
    )
    snowflake_role: str = Field(
        min_length=1,
        description="Snowflake role used when running warehouse queries.",
    )
    snowflake_warehouse: str = Field(
        min_length=1,
        description="Snowflake virtual warehouse used for compute.",
    )
    snowflake_database: str = Field(
        min_length=1,
        description="Target Snowflake database name.",
    )
    snowflake_raw_schema: str = Field(
        default="RAW",
        min_length=1,
        description="Target Snowflake schema for raw loaded tables.",
    )

    @field_validator("snowflake_private_key_passphrase")
    @classmethod
    def reject_whitespace_passphrase(cls, value: SecretStr) -> SecretStr:
        """Reject whitespace-only passphrases without modifying valid passphrases."""
        return validate_non_whitespace_secret(value)

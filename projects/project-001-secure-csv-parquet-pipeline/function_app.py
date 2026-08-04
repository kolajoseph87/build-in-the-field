import logging

import azure.functions as func

from src.azure_pipeline import process_landing_blob


app = func.FunctionApp()


@app.function_name(name="secure_csv_to_parquet")
@app.blob_trigger(
    arg_name="input_blob",
    path="landing/{name}",
    connection="PipelineStorage",
    source="EventGrid",
)
def secure_csv_to_parquet(input_blob: func.InputStream) -> None:
    result = process_landing_blob(input_blob.read(), input_blob.name)
    logging.info(
        "pipeline_result status=%s run_id=%s trusted=%s quarantined=%s checksum_prefix=%s",
        result["status"],
        result["run_id"],
        result["trusted_rows"],
        result["quarantined_rows"],
        result["source_checksum"][:12],
    )

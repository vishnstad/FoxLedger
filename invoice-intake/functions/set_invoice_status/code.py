#input_type_name: SetInvoiceStatusInput
#output_type_name: SetInvoiceStatusResult
#function_name: set_invoice_status

from pydantic import BaseModel
from lemma_sdk import FunctionContext, Pod
import datetime

class SetInvoiceStatusInput(BaseModel):
    invoice_id: str
    status: str

class SetInvoiceStatusResult(BaseModel):
    success: bool

async def set_invoice_status(ctx: FunctionContext, data: SetInvoiceStatusInput) -> SetInvoiceStatusResult:
    pod = Pod.from_env()
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    pod.table("invoices").update(
        data.invoice_id,
        {
            "status": data.status,
            "decided_by": ctx.user_email,
            "decided_at": now_iso
        }
    )
    return SetInvoiceStatusResult(success=True)

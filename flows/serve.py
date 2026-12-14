"""Serve the three flows as Prefect deployments: invoices hourly, CRM updates and cases every 15 minutes."""
from prefect import serve

from .case_form import case_form_flow
from .crm_update import crm_update_flow
from .invoices import invoices_flow

if __name__ == "__main__":
    serve(
        invoices_flow.to_deployment(name="hourly", cron="0 * * * *"),
        crm_update_flow.to_deployment(name="every-15-min", cron="*/15 * * * *"),
        case_form_flow.to_deployment(name="every-15-min", cron="*/15 * * * *"),
    )

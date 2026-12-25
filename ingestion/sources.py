"""The source files: raw table name -> file name and expected columns.

Column order matters: it must match the header of the file.
The "lenght" typos are in the source. They are fixed in staging, not here.
"""

from typing import NamedTuple


class Source(NamedTuple):
    file: str
    columns: tuple[str, ...]


# The nine Olist files.
SOURCES = {
    "orders": Source("olist_orders_dataset.csv", (
        "order_id", "customer_id", "order_status", "order_purchase_timestamp",
        "order_approved_at", "order_delivered_carrier_date",
        "order_delivered_customer_date", "order_estimated_delivery_date")),
    "order_items": Source("olist_order_items_dataset.csv", (
        "order_id", "order_item_id", "product_id", "seller_id",
        "shipping_limit_date", "price", "freight_value")),
    "order_payments": Source("olist_order_payments_dataset.csv", (
        "order_id", "payment_sequential", "payment_type",
        "payment_installments", "payment_value")),
    "order_reviews": Source("olist_order_reviews_dataset.csv", (
        "review_id", "order_id", "review_score", "review_comment_title",
        "review_comment_message", "review_creation_date",
        "review_answer_timestamp")),
    "customers": Source("olist_customers_dataset.csv", (
        "customer_id", "customer_unique_id", "customer_zip_code_prefix",
        "customer_city", "customer_state")),
    "sellers": Source("olist_sellers_dataset.csv", (
        "seller_id", "seller_zip_code_prefix", "seller_city", "seller_state")),
    "products": Source("olist_products_dataset.csv", (
        "product_id", "product_category_name", "product_name_lenght",
        "product_description_lenght", "product_photos_qty", "product_weight_g",
        "product_length_cm", "product_height_cm", "product_width_cm")),
    "category_translation": Source("product_category_name_translation.csv", (
        "product_category_name", "product_category_name_english")),
    "geolocation": Source("olist_geolocation_dataset.csv", (
        "geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng",
        "geolocation_city", "geolocation_state")),
}

# The six synthetic files written by crm/generate.py.
CRM_SOURCES = {
    "crm_accounts": Source("crm_accounts.csv", (
        "account_id", "seller_id", "tier", "onboarding_date", "account_manager",
        "status", "updated_at")),
    "crm_contacts": Source("crm_contacts.csv", (
        "contact_id", "customer_unique_id", "acquisition_channel",
        "consent_marketing", "lifecycle_stage")),
    "crm_campaigns": Source("crm_campaigns.csv", (
        "campaign_id", "name", "channel", "start_date", "end_date", "budget_brl")),
    "crm_campaign_touches": Source("crm_campaign_touches.csv", (
        "touch_id", "campaign_id", "contact_id", "sent_at", "opened", "clicked",
        "converted")),
    "crm_support_tickets": Source("crm_support_tickets.csv", (
        "ticket_id", "order_id", "contact_id", "category", "opened_at",
        "closed_at", "sla_hours", "resolution_status")),
    "crm_opportunities": Source("crm_opportunities.csv", (
        "opportunity_id", "account_id", "stage", "amount_brl", "created_at",
        "close_date", "owner")),
}

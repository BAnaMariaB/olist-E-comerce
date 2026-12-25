"""What the five dashboards show.

Every number is a sum, count, average or division of mart columns. Rules on status, dates or
thresholds live in the dbt models, so a chart here never decides what counts as late or as revenue.
"""

BLUE = "#257de0"
ORANGE = "#f47230"

BRL = {"prefix": "R$ ", "decimals": 0}
BRL_CENTS = {"prefix": "R$ ", "decimals": 2}
PERCENT = {"number_style": "percent", "decimals": 2}
PERCENT_1 = {"number_style": "percent", "decimals": 1}
WHOLE = {"decimals": 0}
TWO = {"decimals": 2}


# --- Small language for measures -------------------------------------------------------------

def total(column):
    return ("sum", column)


def average(column):
    return ("avg", column)


def ratio(top, bottom):
    return ("/", top, bottom)


ROWS = ("count",)


def measure(name, label, formula, style):
    return {"name": name, "label": label, "formula": formula, "style": style}


# The KPIs, written once and reused on every page. Definitions: dbt/models/overview.md.
REVENUE = measure("revenue", "Revenue (GMV)", total("revenue"), BRL)
ORDERS = measure("orders", "Orders", total("is_revenue_status"), WHOLE)
AOV = measure("average_order_value", "Average order value", ratio(total("revenue"), total("is_revenue_status")), BRL_CENTS)
LATE_RATE = measure("late_rate", "Late-delivery rate", ratio(total("is_late"), total("is_delivered_with_dates")), PERCENT)
LATE_ORDERS = measure("late_orders", "Late orders", total("is_late"), WHOLE)
DELIVERED = measure("delivered", "Delivered orders", total("is_delivered_with_dates"), WHOLE)
DELIVERY_DAYS = measure("delivery_days", "Delivery time (days)", average("delivery_days"), TWO)
SELLER_LEG = measure("seller_leg", "Seller leg (days)", average("seller_leg_days"), TWO)
CARRIER_LEG = measure("carrier_leg", "Carrier leg (days)", average("carrier_leg_days"), TWO)
SCORE = measure("review_score", "Average review score", average("review_score"), TWO)
CANCELED = measure("cancellation_rate", "Cancellation rate", ratio(total("is_canceled"), ROWS), PERCENT)
REPEAT = measure("repeat_rate", "Repeat-purchase rate", ratio(total("is_repeat"), total("has_purchased")), PERCENT)
AT_RISK = measure("revenue_at_risk", "Revenue at risk", total("revenue_at_risk"), BRL)
AT_RISK_SHARE = measure("at_risk_share", "Share of revenue at risk", ratio(total("revenue_at_risk"), total("revenue")), PERCENT_1)
FREIGHT_RATIO = measure("freight_ratio", "Freight ratio", ratio(total("freight_ratio_total"), total("priced_item_count")), TWO)
HIGH_FREIGHT = measure("high_freight", "Items with freight at half the price or more", ratio(total("high_freight_items"), total("item_count")), PERCENT_1)
ITEMS = measure("items", "Items", total("item_count"), WHOLE)

# CRM measures. All of them rest on synthetic data.
AT_RISK_CUSTOMERS = measure("at_risk_customers", "At-risk customers", total("is_at_risk_customer"), WHOLE)
TOUCHES = measure("touches", "Touches", total("touches"), WHOLE)
CONVERSIONS = measure("conversions", "Conversions", total("conversions"), WHOLE)
OPEN_RATE = measure("open_rate", "Open rate", ratio(total("opens"), total("touches")), PERCENT_1)
CLICK_RATE = measure("click_rate", "Click rate", ratio(total("clicks"), total("touches")), PERCENT_1)
CONVERSION_RATE = measure("conversion_rate", "Conversion rate", ratio(total("conversions"), total("touches")), PERCENT)
BUDGET = measure("budget", "Budget", total("budget_brl"), BRL)
PER_1000_BRL = measure("per_1000_brl", "Conversions per R$ 1,000", ratio(total("conversions"), total("budget_thousand_brl")), {"decimals": 1})
TICKETS = measure("tickets", "Tickets", ROWS, WHOLE)
CLOSED_TICKETS = measure("closed_tickets", "Closed tickets", total("is_closed"), WHOLE)
BREACH_RATE = measure("breach_rate", "SLA breach rate", ratio(total("is_sla_breached"), total("is_closed")), PERCENT_1)
OPEN_PAST = measure("open_past_deadline", "Open past deadline", total("is_open_past_deadline"), WHOLE)
FOLLOWED = measure("followed", "Tickets followed", total("is_followed_180_days"), WHOLE)
CAME_BACK = measure("came_back", "Bought again", total("has_bought_again"), WHOLE)
RETURN_RATE = measure("return_rate", "Return rate", ratio(total("has_bought_again"), total("is_followed_180_days")), PERCENT)
DEALS = measure("deals", "Deals", ROWS, WHOLE)
DECIDED = measure("decided", "Won or lost", total("is_decided"), WHOLE)
PROPOSAL_RATE = measure("proposal_rate", "Reached proposal", ratio(total("has_proposal"), ROWS), PERCENT_1)
WIN_RATE = measure("win_rate", "Win rate", ratio(total("is_won"), total("is_decided")), PERCENT_1)
DEAL_SIZE = measure("deal_size", "Average deal size", ratio(total("won_amount_brl"), total("is_won")), BRL)
PIPELINE = measure("open_amount", "Open pipeline", total("open_amount_brl"), BRL)

TREND = [("=", "purchase_date>dim_date.is_trend_period", 1)]
MONTH = "purchase_date:month"


# --- Cards -----------------------------------------------------------------------------------

def card(name, display, table, measures, size, *, by=(), where=(), order=None, limit=None,
         labels=None, colors=None, settings=None, about=None, title=None, ignores=()):
    """`name` is the question's own name, so it must be unique. `title` replaces it on the dashboard.
    `ignores` lists dashboard filters that must not act on this card."""
    return {
        "name": name, "title": title or name, "display": display, "table": table, "measures": measures, "by": list(by),
        "where": list(where), "order": order, "limit": limit, "labels": labels or {},
        "colors": colors or {}, "settings": settings or {}, "about": about, "size": size, "ignores": ignores,
    }


def tile(name, table, kpi, about, width=6, title=None):
    return card(name, "scalar", table, [kpi], (width, 3), about=about, title=title)


def trend(name, kpi, width=12, height=6, color=BLUE, about=None, title=None, settings=None):
    return card(name, "line", "fct_orders", [kpi], (width, height), by=[MONTH], where=TREND,
                labels={"purchase_date": "Month of purchase"}, colors={kpi["name"]: color},
                settings={"graph.x_axis.labels_enabled": False, "graph.y_axis.labels_enabled": False, **(settings or {})},
                about=about, title=title)


def bars(name, table, kpi, by, width=12, height=8, color=BLUE, **options):
    options.setdefault("order", ("desc", 0))
    return card(name, "row", table, [kpi], (width, height), by=[by], colors={kpi["name"]: color},
                settings={"graph.show_values": True, "graph.y_axis.labels_enabled": False, "graph.x_axis.labels_enabled": False,
                          # Metabase adds the bars that do not fit up into "Other", which is wrong for a ratio.
                          # This setting and a tall enough card (about 1.6 bars per unit of height) prevent it.
                          "graph.max_categories_enabled": False},
                **options)


def heading(text):
    return {"heading": text, "size": (24, 1)}


def note(text, height=2):
    return {"text": text, "size": (24, height)}


AT_RISK_ABOUT = "Revenue of orders that arrived late or were scored 1 or 2 by the customer."

AT_RISK_CUSTOMER_ABOUT = ("Last purchase 180 days ago or more, and a review of 1 or 2 or an open support ticket. "
                          "The purchases and reviews are real, the tickets are synthetic.")


def synthetic(cards):
    """Say in the title and description of every CRM chart that its data is made up."""
    for item in cards:
        if "table" in item:
            item["name"] += " (synthetic data)"
            item["title"] += " (synthetic data)"
            item["about"] = f"SYNTHETIC DATA. {item['about']}"
    return cards


DASHBOARDS = [
    {
        "name": "1. Executive overview",
        "about": "Top-level health and what to fix first. For the Head of Marketplace Operations.",
        "filters": ["date", "state"],
        "cards": [
            tile("Revenue (GMV)", "fct_orders", REVENUE, "Price plus freight of orders that are delivered, shipped, invoiced, processing or approved. Sales through the marketplace, not Olist's own income.", width=7),
            tile("Orders", "fct_orders", ORDERS, "Orders with a status that counts as revenue.", width=5),
            tile("Average order value", "fct_orders", AOV, "Revenue divided by orders.", width=5),
            tile("Revenue at risk", "fct_seller_orders", AT_RISK, AT_RISK_ABOUT, width=7),
            tile("Average review score", "fct_orders", SCORE, "Mean of the latest review of each order, from 1 to 5."),
            tile("Late-delivery rate", "fct_orders", LATE_RATE, "Delivered orders that arrived after the promised day, divided by delivered orders with both dates."),
            tile("Cancellation rate", "fct_orders", CANCELED, "Orders canceled or unavailable, divided by all orders."),
            tile("Repeat-purchase rate", "dim_customer", REPEAT, "Customers with two or more orders, divided by customers with at least one. Whole period: the date filter does not apply. The state is the customer's latest one."),
            heading("Is growth coming from more orders or from bigger orders?"),
            trend("Revenue per month", REVENUE, width=8),
            trend("Orders per month", ORDERS, width=8),
            trend("Average order value per month", AOV, width=8),
            heading("When do review scores drop?"),
            trend("Average review score per month", SCORE, title="Average review score per month (axis does not start at 0)",
                  settings={"graph.y_axis.unpin_from_zero": True}),
            trend("Late-delivery rate per month", LATE_RATE, color=ORANGE),
            heading("Who are the customers, and what are they worth?"),
            bars("Customers by segment", "dim_customer",
                 measure("customers", "Customers", ROWS, WHOLE), "rfm_segment",
                 about="Recent and high value mean the top two fifths of customers. Whole period: the date filter does not apply."),
            bars("Revenue by segment", "dim_customer", REVENUE, "rfm_segment",
                 about="Whole period: the date filter does not apply."),
            note("Monthly charts run from January 2017 to August 2018. The months outside that range hold too few orders to compare, but the totals at the top include them."),
        ],
    },
    {
        "name": "2. Delivery performance",
        "about": "Where deliveries are late, and on which leg. For the logistics lead.",
        "filters": ["date", "state"],
        "cards": [
            tile("Late-delivery rate (delivery page)", "fct_orders", LATE_RATE, "Delivered orders that arrived after the promised day, divided by delivered orders with both dates.", width=5, title="Late-delivery rate"),
            tile("Late orders", "fct_orders", LATE_ORDERS, "Delivered orders that arrived after the promised day.", width=4),
            tile("Delivery time (days)", "fct_orders", DELIVERY_DAYS, "Average days from purchase to delivery, delivered orders only.", width=5),
            tile("Seller leg (days)", "fct_orders", SELLER_LEG, "Average days from purchase to the carrier.", width=5),
            tile("Carrier leg (days)", "fct_orders", CARRIER_LEG, "Average days from the carrier to the customer.", width=5),
            heading("Is the delay on the seller's side or the carrier's?"),
            card("Average days per leg, by delivery outcome", "bar", "fct_orders", [SELLER_LEG, CARRIER_LEG], (12, 7),
                 by=["delivery_outcome"], where=[("=", "is_delivered_with_dates", 1)],
                 colors={"seller_leg": BLUE, "carrier_leg": ORANGE}, labels={"delivery_outcome": "Outcome"},
                 settings={"stackable.stack_type": "stacked", "graph.show_values": True, "graph.x_axis.labels_enabled": False, "graph.y_axis.title_text": "Days"}),
            card("Late-delivery rate by seller handover", "bar", "fct_seller_orders", [LATE_RATE], (12, 7),
                 by=["handover_outcome"], where=[("=", "has_handover_dates", 1)], colors={"late_rate": ORANGE},
                 labels={"handover_outcome": "Seller handover"},
                 settings={"graph.show_values": True, "graph.x_axis.labels_enabled": False, "graph.y_axis.labels_enabled": False},
                 about="Compares parcels the seller gave to the carrier in time with those handed over after the shipping limit. One row per seller in each order."),
            heading("Which states drive late deliveries?"),
            bars("Late orders by state", "fct_orders", LATE_ORDERS, "delivery_state", width=9, height=12, limit=15, color=ORANGE, ignores=("state",),
                 about="The 15 states with the most late orders. The state filter does not apply."),
            card("Delivery by state", "table", "fct_orders", [DELIVERED, LATE_ORDERS, LATE_RATE, SELLER_LEG, CARRIER_LEG], (15, 12),
                 by=["delivery_state"], order=("desc", 1), labels={"delivery_state": "State", "delivered": "Delivered", "late_orders": "Late", "late_rate": "Late rate", "seller_leg": "Seller days", "carrier_leg": "Carrier days"},
                 ignores=("state",),
                 about="Read the rate next to the number of delivered orders: some states have fewer than 100. The state filter does not apply."),
            heading("How do reviews differ when a delivery is late?"),
            card("Average review score by delivery outcome", "bar", "fct_orders", [SCORE], (12, 7),
                 by=["delivery_outcome"], colors={"review_score": BLUE}, labels={"delivery_outcome": "Outcome"},
                 settings={"graph.show_values": True, "graph.x_axis.labels_enabled": False, "graph.y_axis.labels_enabled": False},
                 about="Scores go with lateness. The data cannot prove that lateness alone causes them."),
            trend("Late-delivery rate per month (delivery page)", LATE_RATE, color=ORANGE, height=7, title="Late-delivery rate per month"),
        ],
    },
    {
        "name": "3. Category performance",
        "about": "Which categories earn, which disappoint, and where freight weighs most. For category managers.",
        "filters": ["date", "state", "category"],
        "cards": [
            tile("Revenue (category page)", "fct_category_orders", REVENUE, "Price plus freight of orders whose status counts as revenue.", width=8, title="Revenue (GMV)"),
            tile("Share of revenue at risk", "fct_category_orders", AT_RISK_SHARE, AT_RISK_ABOUT, width=8),
            tile("Freight ratio", "fct_category_orders", FREIGHT_RATIO, "Average of freight divided by price, item by item. Total freight divided by total price is much lower, because cheap items count as much as expensive ones here.", width=8),
            heading("Which large categories disappoint customers?"),
            bars("Revenue at risk by category", "fct_category_orders", AT_RISK, "category", width=9, height=12, limit=15, color=ORANGE,
                 about=AT_RISK_ABOUT + " The 15 categories with the most."),
            card("The 20 largest categories", "table", "fct_category_orders", [REVENUE, ORDERS, SCORE, LATE_RATE, AT_RISK_SHARE], (15, 12),
                 by=["category"], order=("desc", 0), limit=20, labels={"category": "Category", "revenue": "Revenue", "review_score": "Score", "late_rate": "Late rate", "at_risk_share": "At risk"},
                 about="An order with several categories counts once in each of them."),
            heading("Where is freight heavy compared with the price?"),
            bars("Freight ratio by state", "fct_category_orders", FREIGHT_RATIO, "delivery_state", height=18, ignores=("state",),
                 about="Average of freight divided by price, item by item. The state filter does not apply."),
            card("Freight in the 20 categories with the most items", "table", "fct_category_orders", [ITEMS, FREIGHT_RATIO, HIGH_FREIGHT], (12, 18),
                 by=["category"], order=("desc", 0), limit=20,
                 labels={"category": "Category", "high_freight": "Half the price or more"},
                 about="Last column: share of items whose freight is at least half their price."),
            note("The data only holds orders that were placed. It cannot show how many customers left because of the freight price."),
        ],
    },
    {
        "name": "4. Seller scorecard",
        "about": "Which sellers to coach first. For the seller success team.",
        "filters": ["seller_state"],
        "cards": [
            tile("Sellers in the ranking", "seller_scorecard", measure("sellers", "Sellers", ("sum", "is_ranked"), WHOLE), "Sellers with at least 30 orders and a sale in the last 180 days of the data."),
            tile("Revenue at risk (all sellers)", "seller_scorecard", AT_RISK, AT_RISK_ABOUT),
            tile("Recoverable from the top 20", "seller_scorecard", measure("recoverable_top_20", "Recoverable revenue", total("top_20_recoverable_revenue"), BRL),
                 "What would stop being at risk if the 20 first sellers did as well as the marketplace as a whole. The ranking covers all of Brazil, so a state filter shows only the part of the 20 in that state."),
            tile("Late-handover rate", "fct_seller_orders", measure("late_handover", "Late-handover rate", ratio(total("is_handover_late"), total("has_handover_dates")), PERCENT),
                 "Parcels given to the carrier after the seller's shipping limit, divided by parcels with both dates."),
            heading("If only 20 sellers could be fixed, which ones?"),
            card("The 20 sellers to fix first", "table", "seller_scorecard", None, (24, 19),
                 by=["priority_rank", "seller_code", "seller_state", "order_count", "revenue", "revenue_at_risk", "at_risk_share",
                     "recoverable_revenue", "average_review_score", "late_delivery_rate", "late_handover_rate"],
                 where=[("=", "is_top_20", 1)], order=("asc", "priority_rank"),
                 labels={
                     "priority_rank": "Rank", "seller_code": "Seller", "seller_state": "State", "order_count": "Orders",
                     "revenue": "Revenue", "revenue_at_risk": "At risk", "at_risk_share": "Share at risk",
                     "recoverable_revenue": "Recoverable", "average_review_score": "Score",
                     "late_delivery_rate": "Late deliveries", "late_handover_rate": "Late handovers",
                 },
                 settings={"styles": {
                     "revenue": BRL, "revenue_at_risk": BRL, "recoverable_revenue": BRL, "at_risk_share": PERCENT_1,
                     "average_review_score": TWO, "late_delivery_rate": PERCENT_1, "late_handover_rate": PERCENT_1,
                 }},
                 about="Ranked by recoverable revenue: what would stop being at risk if the seller's at-risk share fell to the marketplace share."),
            card("Late handovers and review score, sellers in the ranking", "scatter", "seller_scorecard", None, (24, 9),
                 by=["late_handover_rate", "average_review_score", "seller_code"],
                 where=[("=", "is_ranked", 1)],
                 labels={"late_handover_rate": "Late-handover rate", "average_review_score": "Average review score", "seller_code": "Seller"},
                 settings={"graph.dimensions": ["late_handover_rate"], "graph.metrics": ["average_review_score"],
                           "graph.x_axis.title_text": "Late-handover rate", "graph.y_axis.title_text": "Average review score",
                           "styles": {"late_handover_rate": PERCENT_1, "average_review_score": TWO},
                           "series_settings": {"average_review_score": {"color": BLUE}}},
                 about="One point per seller."),
            note("When an order has several sellers, a late delivery or a low review counts against each of them, because the data does not say who caused it. Some sellers therefore look worse than they are."),
        ],
    },
    {
        "name": "5. Customers & CRM (synthetic data)",
        "about": "SYNTHETIC DATA. Who to win back, which channel converts, support and seller deals. For the CRM and marketing lead.",
        "filters": ["state"],
        "cards": synthetic([
            note("**This page shows synthetic data.** Olist publishes no campaigns, support tickets or seller deals, so a script invented them around real orders. "
                 "The page shows the method. It says nothing about Olist's real marketing or support. The state filter does not act on campaigns or deals."),
            tile("At-risk customers", "dim_customer", AT_RISK_CUSTOMERS, AT_RISK_CUSTOMER_ABOUT),
            tile("Campaign conversion rate", "campaign_scorecard", CONVERSION_RATE, "Touches followed by a purchase before the campaign ended, divided by all touches."),
            tile("SLA breach rate", "fct_support_tickets", BREACH_RATE, "Closed tickets that took longer than their time limit, divided by closed tickets."),
            tile("Win rate", "fct_opportunities", WIN_RATE, "Deals won, divided by deals won or lost."),
            heading("Which channel converts best for its budget?"),
            bars("Conversions per R$ 1,000", "campaign_scorecard", PER_1000_BRL, "channel", width=9, height=6,
                 about="Conversions divided by budget in thousands of BRL. The cost of each channel is an assumption, and it drives this ranking."),
            card("Channel results", "table", "campaign_scorecard", [TOUCHES, OPEN_RATE, CLICK_RATE, CONVERSIONS, CONVERSION_RATE, BUDGET], (15, 6),
                 by=["channel"], order=("asc", 5), labels={"channel": "Channel", "conversion_rate": "Converted"},
                 about="Conversions are few, so small gaps between conversion rates can be chance."),
            card("Campaign results", "table", "campaign_scorecard", None, (24, 17),
                 by=["campaign_name", "channel", "start_date", "end_date", "touches", "opens", "clicks", "conversions", "budget_brl"],
                 order=("asc", "start_date"),
                 labels={"campaign_name": "Campaign", "channel": "Channel", "start_date": "Start", "end_date": "End", "touches": "Touches",
                         "opens": "Opened", "clicks": "Clicked", "conversions": "Conversions", "budget_brl": "Budget"},
                 settings={"styles": {"budget_brl": BRL}},
                 about="Most campaigns have fewer than 40 conversions, too few to rank them one by one."),
            heading("Which customers are worth winning back?"),
            bars("At-risk customers by segment", "dim_customer", AT_RISK_CUSTOMERS, "rfm_segment", height=6, color=ORANGE,
                 where=[("=", "is_at_risk_customer", 1)], about=AT_RISK_CUSTOMER_ABOUT),
            bars("Customers by lifecycle stage", "dim_customer", measure("customers", "Customers", ROWS, WHOLE), "lifecycle_stage", height=6,
                 about="Lapsed: no purchase in the last 180 days. New: one purchase, in the last 180 days. Active: several purchases, the last one in the last 180 days. Prospect: no order that counts as revenue."),
            heading("Do late support answers go with fewer repeat purchases?"),
            card("Support by category", "table", "fct_support_tickets", [TICKETS, CLOSED_TICKETS, BREACH_RATE, OPEN_PAST], (12, 5),
                 by=["category"], order=("desc", 0), labels={"category": "Category", "closed_tickets": "Closed", "breach_rate": "Breach rate", "open_past_deadline": "Open late"},
                 about="The breach rate covers closed tickets only. Tickets still open after their time limit are in the last column."),
            card("Return rate by SLA outcome", "table", "fct_support_tickets", [FOLLOWED, CAME_BACK, RETURN_RATE], (12, 5),
                 by=["sla_outcome"], where=[("=", "is_followed_180_days", 1)], order=("asc", "sla_outcome"),
                 labels={"sla_outcome": "Ticket"},
                 about="Share of tickets whose customer bought again within 180 days after the time limit. Tickets with less than 180 days of data after it are left out."),
            card("Support by state", "table", "fct_support_tickets", [TICKETS, CLOSED_TICKETS, BREACH_RATE, OPEN_PAST], (24, 12),
                 by=["delivery_state"], order=("desc", 0), limit=12, labels={"delivery_state": "State", "closed_tickets": "Closed"}, ignores=("state",),
                 about="The 12 states with the most tickets, all above 100. Rates in the other states rest on too few tickets. The state filter does not apply."),
            heading("How are the deals with sellers going?"),
            bars("Deals by stage", "fct_opportunities", DEALS, "stage", width=9, height=6, about="Prospect and proposal are still open."),
            card("Deals by account tier", "table", "fct_opportunities", [DEALS, PROPOSAL_RATE, DECIDED, WIN_RATE, DEAL_SIZE, PIPELINE], (15, 6),
                 by=["tier"], order=("desc", 4), labels={"tier": "Tier", "proposal_rate": "Proposal", "deal_size": "Deal size", "open_amount": "Open amount"},
                 about="The average deal size covers deals won. The tier is the seller's current one."),
        ]),
    },
]

import os

SERVICE_URLS = {
    "order":     os.getenv("ORDER_URL", "http://order-service:8001"),
    "inventory": os.getenv("INVENTORY_URL", "http://inventory-service:8002"),
    "payment":   os.getenv("PAYMENT_URL", "http://payment-service:8003"),
}

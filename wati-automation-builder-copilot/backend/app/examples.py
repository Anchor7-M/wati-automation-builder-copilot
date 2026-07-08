EXAMPLE_PROMPTS = [
    {
        "name": "Buyer / Seller routing",
        "prompt": "When a new contact messages us, ask if they are a buyer or seller, then route buyers to sales and send sellers our help article.",
    },
    {
        "name": "Pricing qualification",
        "prompt": "When someone asks about pricing, ask their company size. If they have more than 100 employees assign to enterprise sales, otherwise send the pricing page.",
    },
    {
        "name": "Refund API workflow",
        "prompt": "When a customer asks for a refund, ask for the order id, call our refund status API, then if approved send confirmation, otherwise assign to support.",
    },
]

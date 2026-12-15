# Metric definitions (retail starter set; confirm each with the person)
| Metric | Business definition | Formula | Source | Filters | Grain | Owner | Agreed |
|---|---|---|---|---|---|---|---|
| Net revenue | Value of goods sold after returns and discounts | sum(revenue) | POS / orders | cancelled, test and staff orders out; VAT: <in/out> | day × store × category | Finance | |
| Orders | Distinct orders / receipts | count(distinct order_id) | POS / orders | same as revenue | day × store | Commercial | |
| Average order value | Revenue per order | net revenue / orders | derived | same as revenue | period × store | Commercial | |
| Units | Units sold | sum(units) | POS | returns as negative units: <yes/no> | day × store × category | Commercial | |
| Average selling price | Revenue per unit, per category | revenue / units | derived | per category only | period × category | Pricing | |
| Like-for-like growth | Growth on stores open in both full periods | (rev_B − rev_A) / rev_A on LFL stores | derived | opening/closure/refit rule: <rule> | period | Finance | |
| Stock-out rate | Share of store-category-days with zero stock | mean(stockout) | inventory | stock measured at <open/close> | day × store × category | Supply chain | |
| Return rate | Returned value / sold value | returns / gross revenue | POS | by sale period | period × category | Commercial | |
| Gross margin % | (revenue − COGS) / revenue | derived | ERP | cost basis: <standard/FIFO> | period × category | Finance | |

-- 01 Reconcile units across the period
SELECT sum(supply) AS available,sum(sold) sold,sum(wasted) waste,sum(supply-sold-wasted) AS remaining FROM daily;
-- 02 Separate expiry and damage
SELECT category,sum(expired) expired,sum(damaged) damaged,sum(loss) loss FROM daily GROUP BY category ORDER BY loss DESC;
-- 03 Compare store waste rates with end-of-day unavailability
SELECT store,round(100.0*wasted/nullif(supply,0),2) waste_pct,round(100.0*empty_days/observed_days,2) empty_pct FROM branches;
-- 04 Compare products within each category
SELECT product,category,loss,dense_rank() OVER(PARTITION BY category ORDER BY loss DESC) loss_rank FROM product_summary;
-- 05 Loss concentration
SELECT product,loss,sum(loss) OVER(ORDER BY loss DESC,product)*1.0/nullif(sum(loss) OVER(),0) cumulative_share FROM product_summary;
-- 06 Revenue ABC
SELECT abc,count(*) products,sum(revenue) revenue,sum(loss) loss FROM product_summary GROUP BY abc;
-- 07 Daily change
WITH x AS (SELECT day,sum(loss) loss FROM daily GROUP BY day) SELECT day,loss,loss-lag(loss) OVER(ORDER BY day) AS change FROM x ORDER BY day DESC;
-- 08 Short-dated batches in expiry order
SELECT * FROM alerts WHERE days_left<=3 ORDER BY days_left,exposure DESC;
-- 09 Do any batches need a hold?
SELECT * FROM alerts WHERE days_left<=0;
-- 10 Positive two-day order suggestions for review
SELECT * FROM replenishment WHERE suggested>0 ORDER BY suggested DESC;
-- 11 Compare waste across suppliers by category
SELECT category,supplier,sum(supply) supply,round(sum(wasted)*100.0/nullif(sum(supply),0),2) waste_pct FROM suppliers GROUP BY category,supplier ORDER BY category,waste_pct DESC;
-- 12 Count days that ended empty
SELECT product,store,sum(empty_day) empty_days,count(*) observed_days FROM daily GROUP BY store,product ORDER BY empty_days DESC;
-- 13 Discount spend and volume
SELECT product,sum(discounted) discounted,sum(markdown) discounts,sum(revenue) net_sales FROM flows GROUP BY product ORDER BY discounts DESC;
-- 14 Highest cost branches for each product
SELECT product,store,sum(loss) loss,rank() OVER(PARTITION BY product ORDER BY sum(loss) DESC) ranking FROM daily GROUP BY product,store;
-- 15 Cost of discarded units by supplier
SELECT supplier,sum(expired*cost) expiry_cost,sum(damaged*cost) damage_cost FROM flows GROUP BY supplier;
-- 16 Average stock at cost and turns over observed period
SELECT store,product,round(sum(revenue-loss-contribution)/nullif(avg(stock_cost),0),2) turns FROM daily GROUP BY store,product;
-- 17 Sales for last seven observed days
SELECT store,product,rolling_sold FROM ordered_days WHERE recency=1;
-- 18 Contribution after waste before operating expenses
SELECT category,sum(revenue) net_sales,sum(contribution) contribution FROM daily GROUP BY category;
-- 19 Short dated share of final inventory cost
SELECT store,sum(CASE WHEN days_left<=3 THEN exposure ELSE 0 END)/nullif(sum(exposure),0) share FROM alerts GROUP BY store;
-- 20 Compare store-product waste to network
SELECT store,product,sum(loss) AS lost,sum(loss)/nullif(sum(sum(loss)) OVER(PARTITION BY product),0) AS share FROM daily GROUP BY store,product;

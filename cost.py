"""Cloud cost per 1,000 requests from a saved run. YOU look up the price and write the date in your report.
python cost.py reports/eval_results.json --in-price 3.00 --out-price 15.00   (USD per 1M tokens)"""
import argparse, json
p = argparse.ArgumentParser()
p.add_argument("file"); p.add_argument("--in-price", type=float, required=True); p.add_argument("--out-price", type=float, required=True)
a = p.parse_args()
s = json.load(open(a.file))["summary"]
cost = 1000 * (s["avg_tokens_in"] * a.in_price + s["avg_tokens_out"] * a.out_price) / 1e6
print(f"avg in={s['avg_tokens_in']} out={s['avg_tokens_out']} -> ${cost:.2f} per 1,000 requests")

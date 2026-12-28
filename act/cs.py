#!/usr/bin/env python3
import calendar
import json
import re
import subprocess
import time
from datetime import datetime
from pathlib import Path

USER = "colin-i"
CORES = 2
INTERVAL = 30 * 60  # 30 de minute
SKU_RE = re.compile(r"^codespaces_compute_d(\d+)$")

def used_core_hours(now):
	out = subprocess.run(
		["gh", "api",
		 f"/users/{USER}/settings/billing/usage/summary?year={now.year}&month={now.month}"],
		capture_output=True, text=True, check=True,
	).stdout
	total = 0.0
	for item in json.loads(out).get("usageItems", []):
		m = SKU_RE.match(item.get("sku", ""))
		if m:
			total += item["grossQuantity"] * int(m.group(1))
	return total

def check():
	now = datetime.now()
	allowance = float(Path("~/csp").expanduser().read_text().strip())  # core-hours

	# core-hours -> minute de codespace pe CORES nuclee
	to_min = 60 / CORES
	total_min = allowance * to_min
	used_min = used_core_hours(now) * to_min

	days_in_month = calendar.monthrange(now.year, now.month)[1]
	per_day = total_min / days_in_month
	target = per_day * now.day  # maximul permis până la finalul zilei curente

	diff = target - used_min
	global remaining
	remaining = total_min - used_min
	print(f"[{now:%Y-%m-%d %H:%M}] ziua {now.day}/{days_in_month}"
		f", {per_day:.0f} min/zi, target {target:.0f} min, folosit {used_min:.0f} min"
		f", codespace time: {diff:+.0f} minutes"
		f", remaining: {remaining:.0f} min"
		, flush=True)

def ssh_running():
	# 0 = a găsit cel puțin un proces
	return subprocess.run(
		["pgrep", "-f", "^gh codespace ssh"],
		stdout=subprocess.DEVNULL,
	).returncode == 0

def safe_check():
	try:
		check()
	except Exception as e:
		print(f"eroare: {e}", flush=True)

def main():
	safe_check()  # print la pornire, indiferent de ssh
	if remaining!=0:
		while True:
			time.sleep(INTERVAL)
			if ssh_running():
				safe_check()

if __name__ == "__main__":
	main()

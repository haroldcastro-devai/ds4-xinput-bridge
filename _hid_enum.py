import sys

sys.path.insert(0, r"C:\Users\pcere\AppData\Local\Temp\opencode\hidlib")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import hid

print("hid version:", getattr(hid, "__version__", "?"))
for d in hid.enumerate():
    if d.get("vendor_id") == 0x054C or "Wireless" in (d.get("product_string") or ""):
        print(
            "path=", d.get("path"),
            "| vid=%04x pid=%04x" % (d.get("vendor_id") or 0, d.get("product_id") or 0),
            "| usage_page=%s usage=%s" % (d.get("usage_page"), d.get("usage")),
            "| product=", d.get("product_string"),
            "| mfr=", d.get("manufacturer_string"),
        )

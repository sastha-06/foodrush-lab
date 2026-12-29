"""Exercise 0: checks that everything needed for Lab 1 works.  Run:  python check_setup.py"""
import importlib, sys

ok = True
def show(good, label, detail=""):
    global ok
    ok &= good
    print(f"  [{'OK' if good else 'XX'}] {label:<28} {detail}")

print("Python and libraries")
show(sys.version_info >= (3, 10), "Python 3.10 or newer", sys.version.split()[0])
if sys.version_info >= (3, 14):
    print("  [!!] Python 3.14: everything works except ydata-profiling (Exercise 8 uses Sweetviz only).")
for mod in ["pandas", "pyarrow", "requests", "dotenv", "psycopg", "sqlalchemy", "boto3", "moto", "ydata_profiling", "sweetviz"]:
    if mod == "ydata_profiling" and sys.version_info >= (3, 14):
        continue
    try:
        m = importlib.import_module(mod)
        show(True, mod, getattr(m, "__version__", ""))
    except Exception as e:
        show(False, mod, f"not installed ({type(e).__name__})")

print("PostgreSQL database 'foodrush'")
try:
    from sqlalchemy import create_engine, text
    import config
    with create_engine(config.DB_URL).connect() as con:
        for t in ["restaurants", "customers", "riders", "dishes", "orders", "order_items"]:
            n = con.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()
            show(n > 0, f"table {t}", f"{n} rows")
except SystemExit as e:
    show(False, "settings", str(e))
except Exception as e:
    show(False, "connection", str(e).splitlines()[0][:90])

print("Internet access to the lab APIs")
try:
    import requests
    for name, url in [("Open-Meteo", "https://api.open-meteo.com/v1/forecast?latitude=11.0&longitude=76.96&hourly=temperature_2m&forecast_days=1"),
                      ("DummyJSON", "https://dummyjson.com/products?limit=1")]:
        try:
            r = requests.get(url, timeout=10)
            show(r.status_code == 200, name, f"HTTP {r.status_code}")
        except Exception as e:
            show(False, name, type(e).__name__)
except ImportError:
    pass

print("\nALL CHECKS PASSED" if ok else "\nSome checks failed: fix them before starting the exercises.")

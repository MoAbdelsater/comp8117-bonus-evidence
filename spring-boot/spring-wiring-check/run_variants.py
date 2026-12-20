"""Applies each experiment variant to the scratch copy, runs the probe, collects results.

WARNING: between variants this script runs "git checkout -- ." and "git clean -fdq" in
<project dir>. Never point it at the team repository. It refuses to run unless
<project dir> contains a committed file named .scratch-copy.

Rerun from scratch (PowerShell, about 4 minutes for all 15 runs):
  robocopy <team repo>\\grocery-essentials C:\\temp\\ge /E /XD offline_store_pages target .git archive
  copy SpringProbeTest.java C:\\temp\\ge\\src\\test\\java\\groceryessentials\\web\\
  cd C:\\temp\\ge; git init; New-Item .scratch-copy; git add -A; git commit -m baseline
  python run_variants.py C:\\temp\\ge C:\\temp\\out V0-baseline E1a-service-outside-scan E1b-scan-widened
      E2a-two-pagelookups E2b-primary E2c-name-match E2d-name-match-no-parameters
      E2e-baseline-no-parameters E3a-direct-basket-proxy-no E3b-direct-basket-default-proxy
      E3c-direct-basket-proxy-not-final E3d-singleton-basket E4-self-invocation
      E5a-sixth-store-enum-only E5b-sixth-store-cases-and-csv
  Results: C:\\temp\\out\\results.txt (compare with raw-results.txt). Needs Maven with the
  project's dependencies already downloaded (-o runs offline).

Fixes (Dec 13; about 3 minutes; TwoShopperBasketTest.java must sit next to this script):
  python run_variants.py C:\\temp\\ge C:\\temp\\out-fixes F1a-two-shopper-test
      F1b-two-shopper-test-vs-E3d F2-stores-from-enum-vs-E5b F3-full-suite-with-both-fixes
  Compare with raw-results-fixes.txt.

Usage: python run_variants.py <project dir> <out dir> <variant> [<variant> ...]
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
OUT = Path(sys.argv[2])
if not (ROOT / ".scratch-copy").is_file():
    raise SystemExit(f"{ROOT} has no .scratch-copy marker: refusing to reset it with git (see the docstring)")
OUT.mkdir(parents=True, exist_ok=True)

APP = "src/main/java/groceryessentials/web/GroceryWebApplication.java"
CTRL = "src/main/java/groceryessentials/web/ShopController.java"
BASKET = "src/main/java/groceryessentials/model/Basket.java"
STORE = "src/main/java/groceryessentials/model/Store.java"
POM = "pom.xml"


def edit(rel, old, new, count=1):
    p = ROOT / rel
    text = p.read_text(encoding="utf-8").replace("\r\n", "\n")
    found = text.count(old)
    if found != count:
        raise SystemExit(f"{rel}: expected {count} of {old!r}, found {found}")
    p.write_text(text.replace(old, new), encoding="utf-8")


def create(rel, text):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


# ---- edits -------------------------------------------------------------
def e1_service():
    create("src/main/java/groceryessentials/service/PriceAlerts.java",
           "package groceryessentials.service;\n\nimport org.springframework.stereotype.Service;\n\n"
           "/** Experiment E1: an annotated class outside the scanned package. */\n"
           "@Service\npublic class PriceAlerts {\n}\n")
    edit(CTRL, "public ShopController(GroceryTracker tracker, ObjectProvider<Basket> baskets) {",
         "public ShopController(GroceryTracker tracker, ObjectProvider<Basket> baskets,\n"
         "            groceryessentials.service.PriceAlerts alerts) {")


def e1_widen():
    edit(APP, "@SpringBootApplication\n", "@SpringBootApplication(scanBasePackages = \"groceryessentials\")\n")


def e2_second_bean():
    edit(APP, "    @Bean\n    @SessionScope",
         "    @Bean\n    PageLookup emptyPages() {\n"
         "        return PageLookup.load(Path.of(\"no-such-pages.csv\"), Path.of(\"no-such-folder\"));\n"
         "    }\n\n    @Bean\n    @SessionScope")


def e2_primary():
    edit(APP, "    @Bean\n    PageLookup pageLookup(",
         "    @Bean\n    @org.springframework.context.annotation.Primary\n    PageLookup pageLookup(")


def e2_rename():
    edit(APP, "PageLookup pages) throws IOException {\n        return GroceryTracker.load(folder, pages);",
         "PageLookup pageLookup) throws IOException {\n        return GroceryTracker.load(folder, pageLookup);")


def no_parameters():
    edit(POM, "            <!-- Runs the JUnit 5 tests",
         "            <plugin>\n                <groupId>org.apache.maven.plugins</groupId>\n"
         "                <artifactId>maven-compiler-plugin</artifactId>\n"
         "                <configuration><parameters>false</parameters></configuration>\n"
         "            </plugin>\n            <!-- Runs the JUnit 5 tests")


def e3_direct():
    edit(CTRL, "private final ObjectProvider<Basket> baskets;", "private final Basket basket;")
    edit(CTRL, "ObjectProvider<Basket> baskets) {", "Basket basket) {")
    edit(CTRL, "this.baskets = baskets;", "this.basket = basket;")
    p = ROOT / CTRL
    text = p.read_text(encoding="utf-8")
    n = text.count("baskets.getObject()")
    p.write_text(text.replace("baskets.getObject()", "basket"), encoding="utf-8")
    print(f"  e3_direct: replaced {n} uses of baskets.getObject()")


def e3_default_proxy():
    edit(APP, "@SessionScope(proxyMode = ScopedProxyMode.NO)", "@SessionScope")


def e3_not_final():
    edit(BASKET, "public final class Basket {", "public class Basket {")


def e3_singleton():
    edit(APP, "    @SessionScope(proxyMode = ScopedProxyMode.NO)\n", "")


def e4_cache():
    create("src/test/java/groceryessentials/web/ProbeCache.java",
           "package groceryessentials.web;\n\n"
           "import java.util.concurrent.atomic.AtomicInteger;\n"
           "import org.springframework.cache.annotation.Cacheable;\n"
           "import org.springframework.cache.annotation.EnableCaching;\n"
           "import org.springframework.stereotype.Component;\n\n"
           "/** Experiment E4: a proxy-based feature (@Cacheable) called from outside and from inside. */\n"
           "@Component\n@EnableCaching\npublic class ProbeCache {\n"
           "    private final AtomicInteger computed = new AtomicInteger();\n\n"
           "    @Cacheable(\"probe\")\n"
           "    public String price(String key) {\n        computed.incrementAndGet();\n        return key;\n    }\n\n"
           "    public String priceTwiceFromInside(String key) {\n        price(key);\n        return price(key);\n    }\n\n"
           "    public int computed() {\n        return computed.get();\n    }\n}\n")


def e5_enum():
    edit(STORE, "    METRO,\n    SOBEYS;", "    METRO,\n    NO_FRILLS,\n    SOBEYS;")


def e5_cases_and_csv():
    edit(STORE, '            case FRESHCO -> "FreshCo";', '            case FRESHCO -> "FreshCo";\n            case NO_FRILLS -> "No Frills";')
    edit(STORE, '            case FRESHCO -> "FC";', '            case FRESHCO -> "FC";\n            case NO_FRILLS -> "NF";')
    src = (ROOT / "data/Sobeys/sobeys_products.csv").read_text(encoding="utf-8").splitlines()
    header, rows = src[0], [r for r in src[1:] if "Bonne Maman Strawberry Jam" in r][:1]
    if not rows:
        raise SystemExit("no source row for E5")
    out = [header]
    for i, r in enumerate(rows):
        cols = r.split(",")
        cols[0] = "NO_FRILLS"
        cols[1] = "Windsor - Test"
        cols[5] = "4.49"
        cols[6] = ""
        cols[14] = f"https://www.nofrills.ca/test-product-{i + 1}"
        out.append(",".join(cols))
    create("data/nofrills_products.csv", "\n".join(out) + "\n")


# ---- fixes (Dec 13): the two changes Section 6 of the report recommends ----
def f1_two_shopper_test():
    src = Path(__file__).resolve().parent / "TwoShopperBasketTest.java"
    create("src/test/java/groceryessentials/web/TwoShopperBasketTest.java", src.read_text(encoding="utf-8"))


def f2_stores_from_enum():
    edit(CTRL, '        model.addAttribute("stores", List.of(\n'
               '                Store.METRO,\n'
               '                Store.FOOD_BASICS,\n'
               '                Store.GIANT_TIGER,\n'
               '                Store.SOBEYS,\n'
               '                Store.FRESHCO));',
         '        model.addAttribute("stores", List.of(Store.values()));')


VARIANTS = {
    "V0-baseline": ([], {}),
    "E1a-service-outside-scan": ([e1_service], {}),
    "E1b-scan-widened": ([e1_service, e1_widen], {}),
    "E2a-two-pagelookups": ([e2_second_bean], {}),
    "E2b-primary": ([e2_second_bean, e2_primary], {}),
    "E2c-name-match": ([e2_second_bean, e2_rename], {}),
    "E2d-name-match-no-parameters": ([e2_second_bean, e2_rename, no_parameters], {}),
    "E2e-baseline-no-parameters": ([no_parameters], {}),
    "E3a-direct-basket-proxy-no": ([e3_direct], {}),
    "E3b-direct-basket-default-proxy": ([e3_direct, e3_default_proxy], {}),
    "E3c-direct-basket-proxy-not-final": ([e3_direct, e3_default_proxy, e3_not_final], {}),
    "E3d-singleton-basket": ([e3_singleton], {}),
    "E4-self-invocation": ([e4_cache], {}),
    "E5a-sixth-store-enum-only": ([e5_enum], {}),
    "E5b-sixth-store-cases-and-csv": ([e5_enum, e5_cases_and_csv],
                                      {"probe.search": "Bonne Maman Strawberry Jam", "probe.find": "No Frills|NO_FRILLS"}),
    # Fixes. A third element names the test class to run ("ALL" = the full suite).
    "F1a-two-shopper-test": ([f1_two_shopper_test], {}, "TwoShopperBasketTest"),
    "F1b-two-shopper-test-vs-E3d": ([f1_two_shopper_test, e3_singleton], {}, "TwoShopperBasketTest"),
    "F2-stores-from-enum-vs-E5b": ([e5_enum, e5_cases_and_csv, f2_stores_from_enum],
                                   {"probe.search": "Bonne Maman Strawberry Jam", "probe.find": "No Frills|NO_FRILLS"}),
    "F3-full-suite-with-both-fixes": ([f1_two_shopper_test, f2_stores_from_enum], {}, "ALL"),
}


def run(cmd):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", shell=True)


results = OUT / "results.txt"
for name in sys.argv[3:]:
    edits, props, *rest = VARIANTS[name]
    tests = rest[0] if rest else "SpringProbeTest"
    run("git checkout -- . && git clean -fdq")
    for e in edits:
        e()
    diff = run("git diff --stat && git status --short").stdout
    args = " ".join(f'"-D{k}={v}"' for k, v in {"probe.variant": name, **props}.items())
    select = "" if tests == "ALL" else f"-Dtest={tests} -Dsurefire.failIfNoSpecifiedTests=false"
    proc = run(f"mvn -o -B clean test {select} {args}")
    (OUT / f"{name}.log").write_text(proc.stdout + proc.stderr, encoding="utf-8")
    probe = ROOT / "target" / "probe.txt"
    lines = probe.read_text(encoding="utf-8").splitlines() if probe.exists() and tests == "SpringProbeTest" else []
    if tests != "SpringProbeTest":
        # the surefire "Results:" block: failing tests with their messages, then the totals
        out = proc.stdout.splitlines()
        start = next((i for i, l in enumerate(out) if l.strip().endswith("Results:")), None)
        block = out[start + 1:] if start is not None else []
        block = [l.replace("[INFO] ", "").replace("[ERROR] ", "").replace("[WARNING] ", "")
                 for l in block[:next((i for i, l in enumerate(block) if "BUILD" in l), len(block))]]
        lines = [f"variant={name}", f"tests={tests}"] + ["  " + l.strip() for l in block if l.strip()]
    if not lines:
        errs = [l for l in proc.stdout.splitlines() if re.search(r"\[ERROR\].*\.java:\[\d+", l)]
        lines = [f"variant={name}", "build=FAILED (compile)"] + [
            "  " + re.sub(r"^.*?src[\\/]", "src/", l) for l in errs]
    with results.open("a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n  changed: " + " ".join(diff.split()) + "\n\n")
    print("\n".join(lines))
    print()
run("git checkout -- . && git clean -fdq")

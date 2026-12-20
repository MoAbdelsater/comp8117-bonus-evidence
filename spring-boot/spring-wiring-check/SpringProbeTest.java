package groceryessentials.web;

import groceryessentials.model.GroceryProduct;
import groceryessentials.search.PageLookup;
import groceryessentials.service.GroceryTracker;

import java.io.IOException;
import java.net.CookieManager;
import java.net.CookiePolicy;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.Arrays;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import org.junit.jupiter.api.Test;
import org.springframework.aop.support.AopUtils;
import org.springframework.boot.SpringApplication;
import org.springframework.context.ConfigurableApplicationContext;

/**
 * Experiment probe (not part of the team project). Starts the real application
 * as WebFlowTest does, then records: whether start-up succeeded and why not;
 * whether two shoppers with separate cookies share a basket; the proxy-based
 * cache probe when present; and an optional search. Writes one line per fact to
 * target/probe.txt.
 */
class SpringProbeTest {

    private static final Path OUT = Path.of("target", "probe.txt");
    private static final Pattern BASKET = Pattern.compile("Basket · (\\d+)");

    @Test
    void probe() throws Exception {
        String variant = System.getProperty("probe.variant", "unnamed");
        write("variant=" + variant);
        boolean names = Arrays.stream(GroceryWebApplication.class.getDeclaredMethods())
                .filter(m -> m.getName().equals("groceryTracker"))
                .flatMap(m -> Arrays.stream(m.getParameters()))
                .allMatch(p -> p.isNamePresent());
        write("parameterNamesCompiledIn=" + names);

        ConfigurableApplicationContext app;
        try {
            app = SpringApplication.run(GroceryWebApplication.class,
                    "--server.port=0", "--spring.main.banner-mode=off", "--logging.level.root=ERROR");
        } catch (Throwable t) {
            write("startup=FAILED");
            Throwable c = t;
            int depth = 0;
            while (c != null && depth < 8) {
                write("  cause[" + depth + "]=" + c.getClass().getName() + ": " + oneLine(c.getMessage()));
                c = c.getCause();
                depth++;
            }
            return;
        }

        try {
            write("startup=OK");
            long appBeans = Arrays.stream(app.getBeanDefinitionNames())
                    .map(app::getType)
                    .filter(type -> type != null && type.getName().startsWith("groceryessentials"))
                    .count();
            write("applicationBeans=" + appBeans + " " + Arrays.stream(app.getBeanDefinitionNames())
                    .filter(n -> { Class<?> ty = app.getType(n); return ty != null && ty.getName().startsWith("groceryessentials"); })
                    .toList());
            write("pageLookupBeans=" + Arrays.toString(app.getBeanNamesForType(PageLookup.class)));

            String base = "http://localhost:" + app.getEnvironment().getProperty("local.server.port");
            HttpClient a = shopper();
            HttpClient b = shopper();

            HttpResponse<String> home = a.send(get(base + "/"), HttpResponse.BodyHandlers.ofString());
            write("A GET / status=" + home.statusCode() + " basketHeader=" + count(home.body()));

            if (home.statusCode() == 200) {
                GroceryTracker tracker = app.getBean(GroceryTracker.class);
                GroceryProduct p = tracker.allProducts().stream()
                        .filter(x -> x.getCategory() != null && !x.getCategory().isBlank())
                        .findFirst().orElseThrow();
                String form = "store=" + enc(p.getRetailer().name())
                        + "&location=" + enc(p.getStoreLocation())
                        + "&url=" + enc(p.getSourceUrl());
                HttpResponse<String> add = a.send(HttpRequest.newBuilder(URI.create(base + "/basket/items"))
                        .header("Content-Type", "application/x-www-form-urlencoded")
                        .header("Accept", "text/html")
                        .POST(HttpRequest.BodyPublishers.ofString(form)).build(),
                        HttpResponse.BodyHandlers.ofString());
                write("A POST /basket/items status=" + add.statusCode() + " (offer: " + p.getRetailer() + ", " + p.getName() + ")");

                HttpResponse<String> basketA = a.send(get(base + "/basket"), HttpResponse.BodyHandlers.ofString());
                HttpResponse<String> basketB = b.send(get(base + "/basket"), HttpResponse.BodyHandlers.ofString());
                write("A GET /basket status=" + basketA.statusCode() + " basketHeader=" + count(basketA.body()));
                write("B GET /basket status=" + basketB.statusCode() + " basketHeader=" + count(basketB.body()));
            } else {
                write("A GET / body starts: " + oneLine(home.body()).substring(0, Math.min(160, oneLine(home.body()).length())));
            }

            String search = System.getProperty("probe.search", "");
            if (!search.isBlank()) {
                HttpResponse<String> s = a.send(get(base + "/?q=" + enc(search)), HttpResponse.BodyHandlers.ofString());
                String body = s.body();
                Files.writeString(Path.of("target", "search-body.html"), body, StandardCharsets.UTF_8);
                for (String needle : System.getProperty("probe.find", "").split("\\|")) {
                    if (!needle.isBlank()) {
                        write("search '" + search + "' status=" + s.statusCode() + " occurrences of '" + needle + "'=" + occurrences(body, needle));
                    }
                }
                HttpResponse<String> landing = b.send(get(base + "/"), HttpResponse.BodyHandlers.ofString());
                Files.writeString(Path.of("target", "landing-body.html"), landing.body(), StandardCharsets.UTF_8);
                for (String needle : System.getProperty("probe.find", "").split("\\|")) {
                    if (!needle.isBlank()) {
                        write("landing page occurrences of '" + needle + "'=" + occurrences(landing.body(), needle));
                    }
                }
            }

            if (app.containsBean("probeCache")) {
                Object cache = app.getBean("probeCache");
                write("probeCache isAopProxy=" + AopUtils.isAopProxy(cache) + " class=" + cache.getClass().getName());
                var price = cache.getClass().getMethod("price", String.class);
                var inside = cache.getClass().getMethod("priceTwiceFromInside", String.class);
                var computed = cache.getClass().getMethod("computed");
                price.invoke(cache, "a");
                price.invoke(cache, "a");
                int afterOutside = (int) computed.invoke(cache);
                inside.invoke(cache, "b");
                int afterInside = (int) computed.invoke(cache);
                write("cache: 2 calls from outside, same key -> method body ran " + afterOutside + " time(s)");
                write("cache: 1 outer call making 2 inner calls, same key -> method body ran " + (afterInside - afterOutside) + " time(s)");
            }
        } finally {
            app.close();
        }
    }

    private static HttpClient shopper() {
        return HttpClient.newBuilder()
                .cookieHandler(new CookieManager(null, CookiePolicy.ACCEPT_ALL))
                .followRedirects(HttpClient.Redirect.NEVER)
                .build();
    }

    private static HttpRequest get(String url) {
        return HttpRequest.newBuilder(URI.create(url)).header("Accept", "text/html").GET().build();
    }

    private static String count(String body) {
        Matcher m = BASKET.matcher(body);
        return m.find() ? m.group(1) : "not shown";
    }

    private static int occurrences(String body, String needle) {
        int n = 0;
        for (int i = body.indexOf(needle); i >= 0; i = body.indexOf(needle, i + needle.length())) n++;
        return n;
    }

    private static String enc(String s) {
        return URLEncoder.encode(s, StandardCharsets.UTF_8);
    }

    private static String oneLine(String s) {
        return s == null ? "" : s.replaceAll("\\s+", " ").trim();
    }

    private static void write(String line) throws IOException {
        Files.createDirectories(OUT.getParent());
        Files.writeString(OUT, line + System.lineSeparator(), StandardCharsets.UTF_8,
                StandardOpenOption.CREATE, StandardOpenOption.APPEND);
    }
}

package groceryessentials.web;

import static org.junit.jupiter.api.Assertions.assertEquals;

import groceryessentials.model.GroceryProduct;
import groceryessentials.service.GroceryTracker;

import java.net.CookieManager;
import java.net.CookiePolicy;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;
import org.springframework.boot.SpringApplication;
import org.springframework.context.ConfigurableApplicationContext;

/**
 * Proposed test, written after the defense (not part of the team project).
 * Two shoppers with separate cookies must never share a basket. Removing
 * @SessionScope from basket() in GroceryWebApplication turns the basket into a
 * singleton (CWE-488, exposure of data to the wrong session); the application
 * still starts, every other test still passes, and this test fails.
 */
class TwoShopperBasketTest {

    private static final Pattern BASKET = Pattern.compile("Basket · (\\d+)");

    private static ConfigurableApplicationContext app;
    private static String base;

    @BeforeAll
    static void startTheApp() {
        app = SpringApplication.run(GroceryWebApplication.class,
                "--server.port=0", "--spring.main.banner-mode=off", "--logging.level.root=WARN");
        base = "http://localhost:" + app.getEnvironment().getProperty("local.server.port");
    }

    @AfterAll
    static void stopTheApp() {
        if (app != null) {
            app.close();
        }
    }

    @Test
    void oneShoppersItemNeverAppearsInAnotherShoppersBasket() throws Exception {
        HttpClient shopperA = shopper();
        HttpClient shopperB = shopper();

        GroceryProduct offer = app.getBean(GroceryTracker.class).allProducts().stream()
                .filter(p -> p.getCategory() != null && !p.getCategory().isBlank())
                .findFirst().orElseThrow();
        String form = "store=" + enc(offer.getRetailer().name())
                + "&location=" + enc(offer.getStoreLocation())
                + "&url=" + enc(offer.getSourceUrl());
        HttpResponse<String> added = shopperA.send(HttpRequest.newBuilder(URI.create(base + "/basket/items"))
                        .header("Content-Type", "application/x-www-form-urlencoded")
                        .header("Accept", "text/html")
                        .POST(HttpRequest.BodyPublishers.ofString(form)).build(),
                HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
        assertEquals(302, added.statusCode(), "adding an offer should redirect");

        assertEquals(1, basketCount(shopperA), "shopper A should see the item they added");
        assertEquals(0, basketCount(shopperB), "shopper B must not see shopper A's item");
    }

    private static HttpClient shopper() {
        return HttpClient.newBuilder()
                .cookieHandler(new CookieManager(null, CookiePolicy.ACCEPT_ALL))
                .followRedirects(HttpClient.Redirect.NEVER)
                .build();
    }

    private static int basketCount(HttpClient shopper) throws Exception {
        HttpResponse<String> page = shopper.send(HttpRequest.newBuilder(URI.create(base + "/basket"))
                        .header("Accept", "text/html").GET().build(),
                HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
        assertEquals(200, page.statusCode());
        Matcher m = BASKET.matcher(page.body());
        return m.find() ? Integer.parseInt(m.group(1)) : -1;
    }

    private static String enc(String s) {
        return URLEncoder.encode(s, StandardCharsets.UTF_8);
    }
}

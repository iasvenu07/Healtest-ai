package com.healtest;

import com.sun.net.httpserver.HttpServer;
import java.io.*;
import java.lang.reflect.Proxy;
import java.net.*;
import java.util.*;
import org.apache.poi.xssf.usermodel.XSSFWorkbook;
import org.openqa.selenium.*;

public class Smoke {
    public static void main(String[] args) throws Exception {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/heal-locator", exchange -> {
            String body = new String(exchange.getRequestBody().readAllBytes());
            byte[] fix = "{\"selector\":\"#new\",\"confidence\":0.9}".getBytes();
            exchange.sendResponseHeaders(body.contains("#old") && body.contains("pruned_dom") ? 200 : 400, fix.length);
            exchange.getResponseBody().write(fix);
            exchange.close();
        });
        server.start();
        try {
            var loader = Smoke.class.getClassLoader();
            var element = (WebElement) Proxy.newProxyInstance(loader, new Class[]{WebElement.class},
                (proxy, method, arguments) -> null);
            var driver = (WebDriver) Proxy.newProxyInstance(loader, new Class[]{WebDriver.class, JavascriptExecutor.class},
                (proxy, method, arguments) -> switch (method.getName()) {
                    case "findElement" -> throw new org.openqa.selenium.NoSuchElementException("changed");
                    case "findElements" -> arguments[0].toString().contains("#new") ? List.of(element) : List.of();
                    case "getCurrentUrl" -> "https://demo.healtest.test/login";
                    case "executeScript" -> List.of(Map.of("text","Buy","tag","button","selector","#new"));
                    default -> throw new UnsupportedOperationException(method.getName());
                });
            var sdk = new SmartDriver(driver, URI.create("http://127.0.0.1:"+server.getAddress().getPort()+"/heal-locator"),"demo");
            if (sdk.find("#old", Map.of("tag","button","text","Buy")) != element) throw new AssertionError();
            var out = new ByteArrayOutputStream();
            sdk.export(out);
            try (var book = new XSSFWorkbook(new ByteArrayInputStream(out.toByteArray()))) {
                if (book.getSheet("Summary").getRow(2).getCell(1).getNumericCellValue()!=1 ||
                    !book.getSheet("Step details").getRow(1).getCell(1).getStringCellValue().equals("#new"))
                    throw new AssertionError();
            }
            System.out.println("SDK retry and workbook passed");
        } finally {
            server.stop(0);
        }
    }
}

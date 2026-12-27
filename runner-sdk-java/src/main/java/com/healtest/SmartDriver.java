package com.healtest;

import java.io.*;
import java.net.URI;
import java.net.http.*;
import java.time.Duration;
import java.util.*;
import org.openqa.selenium.*;
import org.openqa.selenium.json.Json;
import org.apache.poi.xssf.usermodel.XSSFWorkbook;

public final class SmartDriver {
    private final WebDriver driver;
    private final URI endpoint;
    private final String project;
    private final HttpClient http = HttpClient.newHttpClient();
    private final Json json = new Json();
    private final List<String[]> logs = new ArrayList<>();

    public SmartDriver(WebDriver driver, URI endpoint, String project) {
        this.driver = driver;
        this.endpoint = endpoint;
        this.project = project;
    }

    @SuppressWarnings("unchecked")
    public List<Map<String,Object>> snapshot() {
        return (List<Map<String,Object>>) ((JavascriptExecutor) driver)
            .executeScript("return (" + DOM + ")()");
    }

    public WebElement find(String css, Map<String,Object> baseline)
            throws IOException, InterruptedException {
        String replacement = "";
        String status = "Failed";
        try {
            try {
                WebElement el = driver.findElement(By.cssSelector(css));
                status = "Passed";
                return el;
            } catch (org.openqa.selenium.NoSuchElementException missing) {
                String payload = json.toJson(Map.of("project_id", project,
                    "url", driver.getCurrentUrl(), "failed_locator", css,
                    "baseline_fingerprint", baseline, "pruned_dom", snapshot()));
                var request = HttpRequest.newBuilder(endpoint)
                    .timeout(Duration.ofSeconds(10))
                    .header("Content-Type","application/json")
                    .POST(HttpRequest.BodyPublishers.ofString(payload));
                String token = System.getenv("HEALTEST_SESSION");
                if (token != null) request.header("Authorization", "Bearer " + token);
                var response = http.send(request.build(), HttpResponse.BodyHandlers.ofString());
                if (response.statusCode() != 200) throw missing;
                Map<?,?> fix = json.toType(response.body(), Map.class);
                if (((Number)fix.get("confidence")).doubleValue() < .75) throw missing;
                replacement = (String)fix.get("selector");
                var candidates = driver.findElements(By.cssSelector(replacement));
                if (candidates.size()!=1) throw missing;
                status = "Healed";
                return candidates.get(0);
            }
        } finally {
            logs.add(new String[]{css, replacement, status});
        }
    }

    public void export(OutputStream out) throws IOException {
        try (var workbook = new XSSFWorkbook()) {
            var summary = workbook.createSheet("Summary");
            var details = workbook.createSheet("Step details");
            int n = 0;
            for (String status : List.of("Passed","Failed","Healed")) {
                var row = summary.createRow(n++);
                row.createCell(0).setCellValue(status);
                row.createCell(1).setCellValue(logs.stream().filter(l -> l[2].equals(status)).count());
            }
            for (int i=0; i<=logs.size(); i++) {
                var row = details.createRow(i);
                String[] fields = i==0 ? new String[]{"Original","Replacement","Result"} : logs.get(i-1);
                for (int j=0;j<3;j++) row.createCell(j).setCellValue(fields[j]);
            }
            for (int i=0;i<3;i++) details.autoSizeColumn(i);
            workbook.write(out);
        }
    }
    private static final String DOM = """
() => Array.from(document.querySelectorAll('input,button,a,select,textarea,[role=alert],[role=button],h1,h2')).map(e=>{
 let f={tag:e.localName,text:e.innerText?.trim().slice(0,120),label:e.labels?.[0]?.innerText};
 for(let a of ['id','name','type','role','aria-label','placeholder','data-testid']) if(e.hasAttribute(a)) f[a]=e.getAttribute(a);
 for(let a of ['data-testid','id','name','aria-label','placeholder','type','role']){
 if(!f[a])continue;
 let s=a==='id'?'#'+CSS.escape(f.id):f.tag+'['+a+'="'+CSS.escape(f[a])+'"]';
 if(document.querySelectorAll(s).length===1)return {...f,selector:s}
 }
 let n=e,s='';
 while(n && n.parentElement){s=n.localName+':nth-child('+(Array.from(n.parentElement.children).indexOf(n)+1)+')'+(s?'>'+s:'');n=n.parentElement}
 return {...f,selector:s}
})
""";
}

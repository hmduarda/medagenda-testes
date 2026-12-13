/*
   Licensed to the Apache Software Foundation (ASF) under one or more
   contributor license agreements.  See the NOTICE file distributed with
   this work for additional information regarding copyright ownership.
   The ASF licenses this file to You under the Apache License, Version 2.0
   (the "License"); you may not use this file except in compliance with
   the License.  You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.
*/
var showControllersOnly = false;
var seriesFilter = "";
var filtersOnlySampleSeries = true;

/*
 * Add header in statistics table to group metrics by category
 * format
 *
 */
function summaryTableHeader(header) {
    var newRow = header.insertRow(-1);
    newRow.className = "tablesorter-no-sort";
    var cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 1;
    cell.innerHTML = "Requests";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 3;
    cell.innerHTML = "Executions";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 7;
    cell.innerHTML = "Response Times (ms)";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 1;
    cell.innerHTML = "Throughput";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 2;
    cell.innerHTML = "Network (KB/sec)";
    newRow.appendChild(cell);
}

/*
 * Populates the table identified by id parameter with the specified data and
 * format
 *
 */
function createTable(table, info, formatter, defaultSorts, seriesIndex, headerCreator) {
    var tableRef = table[0];

    // Create header and populate it with data.titles array
    var header = tableRef.createTHead();

    // Call callback is available
    if(headerCreator) {
        headerCreator(header);
    }

    var newRow = header.insertRow(-1);
    for (var index = 0; index < info.titles.length; index++) {
        var cell = document.createElement('th');
        cell.innerHTML = info.titles[index];
        newRow.appendChild(cell);
    }

    var tBody;

    // Create overall body if defined
    if(info.overall){
        tBody = document.createElement('tbody');
        tBody.className = "tablesorter-no-sort";
        tableRef.appendChild(tBody);
        var newRow = tBody.insertRow(-1);
        var data = info.overall.data;
        for(var index=0;index < data.length; index++){
            var cell = newRow.insertCell(-1);
            cell.innerHTML = formatter ? formatter(index, data[index]): data[index];
        }
    }

    // Create regular body
    tBody = document.createElement('tbody');
    tableRef.appendChild(tBody);

    var regexp;
    if(seriesFilter) {
        regexp = new RegExp(seriesFilter, 'i');
    }
    // Populate body with data.items array
    for(var index=0; index < info.items.length; index++){
        var item = info.items[index];
        if((!regexp || filtersOnlySampleSeries && !info.supportsControllersDiscrimination || regexp.test(item.data[seriesIndex]))
                &&
                (!showControllersOnly || !info.supportsControllersDiscrimination || item.isController)){
            if(item.data.length > 0) {
                var newRow = tBody.insertRow(-1);
                for(var col=0; col < item.data.length; col++){
                    var cell = newRow.insertCell(-1);
                    cell.innerHTML = formatter ? formatter(col, item.data[col]) : item.data[col];
                }
            }
        }
    }

    // Add support of columns sort
    table.tablesorter({sortList : defaultSorts});
}

$(document).ready(function() {

    // Customize table sorter default options
    $.extend( $.tablesorter.defaults, {
        theme: 'blue',
        cssInfoBlock: "tablesorter-no-sort",
        widthFixed: true,
        widgets: ['zebra']
    });

    var data = {"OkPercent": 96.33738013347607, "KoPercent": 3.6626198665239276};
    var dataset = [
        {
            "label" : "FAIL",
            "data" : data.KoPercent,
            "color" : "#FF6347"
        },
        {
            "label" : "PASS",
            "data" : data.OkPercent,
            "color" : "#9ACD32"
        }];
    $.plot($("#flot-requests-summary"), dataset, {
        series : {
            pie : {
                show : true,
                radius : 1,
                label : {
                    show : true,
                    radius : 3 / 4,
                    formatter : function(label, series) {
                        return '<div style="font-size:8pt;text-align:center;padding:2px;color:white;">'
                            + label
                            + '<br/>'
                            + Math.round10(series.percent, -2)
                            + '%</div>';
                    },
                    background : {
                        opacity : 0.5,
                        color : '#000'
                    }
                }
            }
        },
        legend : {
            show : true
        }
    });

    // Creates APDEX table
    createTable($("#apdexTable"), {"supportsControllersDiscrimination": true, "overall": {"data": [0.8179338541785299, 500, 1500, "Total"], "isController": false}, "titles": ["Apdex", "T (Toleration threshold)", "F (Frustration threshold)", "Label"], "items": [{"data": [0.7131124407315421, 500, 1500, "02 Painel inicial"], "isController": false}, {"data": [0.8629782833505688, 500, 1500, "04 Médicos ativos"], "isController": false}, {"data": [0.8610493031970957, 500, 1500, "06 Agenda do dia (RNF03)"], "isController": false}, {"data": [0.8136611704598236, 500, 1500, "05 Horários livres (RNF03)"], "isController": false}, {"data": [0.303125, 500, 1500, "01 Login"], "isController": false}, {"data": [0.8646911614150836, 500, 1500, "03 Notificações não lidas"], "isController": false}]}, function(index, item){
        switch(index){
            case 0:
                item = item.toFixed(3);
                break;
            case 1:
            case 2:
                item = formatDuration(item);
                break;
        }
        return item;
    }, [[0, 0]], 3);

    // Create statistics table
    createTable($("#statisticsTable"), {"supportsControllersDiscrimination": true, "overall": {"data": ["Total", 87806, 3216, 3.6626198665239276, 951.1237045304402, 3, 30043, 281.0, 2753.0, 11626.800000000003, 30002.0, 97.76459493373505, 99.88601644118604, 43.667700081877825], "isController": false}, "titles": ["Label", "#Samples", "FAIL", "Error %", "Average", "Min", "Max", "Median", "90th pct", "95th pct", "99th pct", "Transactions/s", "Received", "Sent"], "items": [{"data": ["02 Painel inicial", 17716, 631, 3.5617520885075638, 1160.7725784601475, 6, 30043, 231.0, 2180.300000000001, 3705.0499999999847, 22320.659999999996, 19.791958762656254, 54.51541174956235, 8.596246416994653], "isController": false}, {"data": ["04 Médicos ativos", 17406, 612, 3.5160289555325748, 750.299896587383, 3, 30009, 82.0, 745.0, 1219.6499999999978, 19413.850000000013, 19.532109144608977, 27.57609382434231, 8.447126233170584], "isController": false}, {"data": ["06 Agenda do dia (RNF03)", 17078, 561, 3.2849279775149314, 785.7466916500779, 3, 30038, 84.0, 758.0, 1275.0, 21754.889999999992, 19.234494596140937, 5.3302091510546425, 8.662483244925575], "isController": false}, {"data": ["05 Horários livres (RNF03)", 17224, 667, 3.8725034835113794, 831.1672666047378, 4, 30013, 115.0, 1116.5, 1834.75, 20867.25, 19.375406372825832, 6.23182153912372, 9.32229500881365], "isController": false}, {"data": ["01 Login", 800, 100, 12.5, 10514.769999999997, 73, 30014, 6320.0, 30001.9, 30002.0, 30003.0, 1.2283993649175282, 1.4528881492474517, 0.2877171627736643], "isController": false}, {"data": ["03 Notificações não lidas", 17582, 645, 3.6685246274599024, 781.6845637583929, 3, 30011, 82.0, 744.7000000000007, 1209.699999999997, 22027.539999999717, 19.676372796871835, 5.730950483194171, 8.764412345743258], "isController": false}]}, function(index, item){
        switch(index){
            // Errors pct
            case 3:
                item = item.toFixed(2) + '%';
                break;
            // Mean
            case 4:
            // Mean
            case 7:
            // Median
            case 8:
            // Percentile 1
            case 9:
            // Percentile 2
            case 10:
            // Percentile 3
            case 11:
            // Throughput
            case 12:
            // Kbytes/s
            case 13:
            // Sent Kbytes/s
                item = item.toFixed(2);
                break;
        }
        return item;
    }, [[0, 0]], 0, summaryTableHeader);

    // Create error table
    createTable($("#errorsTable"), {"supportsControllersDiscrimination": false, "titles": ["Type of error", "Number of errors", "% in errors", "% in all samples"], "items": [{"data": ["401/Unauthorized", 2515, 78.20273631840796, 2.8642689565633326], "isController": false}, {"data": ["404/Not Found", 81, 2.5186567164179103, 0.0922488212650616], "isController": false}, {"data": ["Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 620, 19.27860696517413, 0.7061020886955334], "isController": false}]}, function(index, item){
        switch(index){
            case 2:
            case 3:
                item = item.toFixed(2) + '%';
                break;
        }
        return item;
    }, [[1, 1]]);

        // Create top5 errors by sampler
    createTable($("#top5ErrorsBySamplerTable"), {"supportsControllersDiscrimination": false, "overall": {"data": ["Total", 87806, 3216, "401/Unauthorized", 2515, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 620, "404/Not Found", 81, "", "", "", ""], "isController": false}, "titles": ["Sample", "#Samples", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors"], "items": [{"data": ["02 Painel inicial", 17716, 631, "401/Unauthorized", 534, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 97, "", "", "", "", "", ""], "isController": false}, {"data": ["04 Médicos ativos", 17406, 612, "401/Unauthorized", 517, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 95, "", "", "", "", "", ""], "isController": false}, {"data": ["06 Agenda do dia (RNF03)", 17078, 561, "401/Unauthorized", 455, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 106, "", "", "", "", "", ""], "isController": false}, {"data": ["05 Horários livres (RNF03)", 17224, 667, "401/Unauthorized", 485, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 101, "404/Not Found", 81, "", "", "", ""], "isController": false}, {"data": ["01 Login", 800, 100, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 100, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["03 Notificações não lidas", 17582, 645, "401/Unauthorized", 524, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 121, "", "", "", "", "", ""], "isController": false}]}, function(index, item){
        return item;
    }, [[0, 0]], 0);

});

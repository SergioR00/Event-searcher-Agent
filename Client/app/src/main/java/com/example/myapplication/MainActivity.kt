package com.example.myapplication

import android.annotation.SuppressLint
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.util.concurrent.TimeUnit

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme {
                Surface(modifier = Modifier.fillMaxSize()) {
                    EventScoutScreen()
                }
            }
        }
    }
}

private val httpClient = OkHttpClient.Builder()
    .connectTimeout(15, TimeUnit.SECONDS)
    .readTimeout(90, TimeUnit.SECONDS)
    .writeTimeout(30, TimeUnit.SECONDS)
    .build()

suspend fun askAgent(prompt: String): String = withContext(Dispatchers.IO) {
    val json = JSONObject().put("prompt", prompt).toString()
    val body = json.toRequestBody("application/json; charset=utf-8".toMediaType())

    val request = Request.Builder()
        .url("http://192.168.0.165:8000/chat")
        .post(body)
        .build()

    httpClient.newCall(request).execute().use { response ->
        val responseBody = response.body?.string().orEmpty()
        if (!response.isSuccessful) {
            throw Exception("Error ${response.code}: $responseBody")
        }
        JSONObject(responseBody).getString("response")
    }
}

@Composable
fun EventScoutScreen() {
    var prompt by remember { mutableStateOf("") }
    var responseText by remember { mutableStateOf("*Aquí aparecerá la respuesta del agente...*") }
    var isLoading by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        Text("Tech & Science Event Scout", style = MaterialTheme.typography.headlineSmall)

        OutlinedTextField(
            value = prompt,
            onValueChange = { prompt = it },
            label = { Text("Tu consulta") },
            placeholder = { Text("Ej: Eventos de IA en Madrid esta semana...") },
            modifier = Modifier
                .fillMaxWidth()
                .height(120.dp)
        )

        Button(
            onClick = {
                if (prompt.isBlank()) return@Button
                scope.launch {
                    isLoading = true
                    responseText = "*Pensando y buscando eventos...*"
                    responseText = try {
                        askAgent(prompt.trim())
                    } catch (e: Exception) {
                        "**Error:** ${e.message}"
                    } finally {
                        isLoading = false
                    }
                }
            },
            enabled = !isLoading,
            modifier = Modifier.align(Alignment.End)
        ) {
            Text(if (isLoading) "Consultando..." else "Enviar")
        }

        MarkdownResponseView(
            markdown = responseText,
            modifier = Modifier
                .fillMaxWidth()
                .weight(1f)
        )
    }
}

@SuppressLint("SetJavaScriptEnabled")
@Composable
fun MarkdownResponseView(
    markdown: String,
    modifier: Modifier = Modifier
) {
    val safeMarkdown = remember(markdown) { JSONObject.quote(markdown) }

    val html = remember(safeMarkdown) {
        """
        <!DOCTYPE html>
        <html lang="es">
        <head>
          <meta charset="UTF-8" />
          <meta name="viewport" content="width=device-width, initial-scale=1.0" />
          <script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
          <style>
            body {
              margin: 0;
              padding: 12px;
              font-family: system-ui, sans-serif;
              font-size: 15px;
              line-height: 1.55;
              color: #1e293b;
              background: #f8fafc;
              word-wrap: break-word;
            }
            a { color: #0284c7; text-decoration: none; }
            .table-wrap { overflow-x: auto; margin: 10px 0; }
            table {
              width: 100%;
              border-collapse: collapse;
              font-size: 13px;
            }
            th, td {
              border: 1px solid #cbd5e1;
              padding: 6px 8px;
              text-align: left;
              vertical-align: top;
            }
            th { background: #e2e8f0; }
            code, pre {
              background: #e2e8f0;
              border-radius: 4px;
              padding: 2px 4px;
            }
            pre { padding: 10px; overflow-x: auto; }
          </style>
        </head>
        <body>
          <div id="content"></div>
          <script>
            const md = $safeMarkdown;
            const content = document.getElementById("content");
            content.innerHTML = marked.parse(md, { breaks: true, gfm: true });
            document.querySelectorAll("table").forEach(table => {
              const wrap = document.createElement("div");
              wrap.className = "table-wrap";
              table.parentNode.insertBefore(wrap, table);
              wrap.appendChild(table);
            });
          </script>
        </body>
        </html>
        """.trimIndent()
    }

    AndroidView(
        modifier = modifier,
        factory = { context ->
            WebView(context).apply {
                settings.javaScriptEnabled = true
                webViewClient = object : WebViewClient() {
                    override fun shouldOverrideUrlLoading(
                        view: WebView?,
                        request: WebResourceRequest?
                    ): Boolean {
                        val url = request?.url ?: return false
                        return if (url.scheme == "http" || url.scheme == "https") {
                            context.startActivity(Intent(Intent.ACTION_VIEW, url))
                            true
                        } else {
                            false
                        }
                    }
                }
            }
        },
        update = { webView ->
            webView.loadDataWithBaseURL(null, html, "text/html", "UTF-8", null)
        }
    )
}
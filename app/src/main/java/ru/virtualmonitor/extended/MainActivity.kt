package ru.virtualmonitor.extended

import android.app.Activity
import android.graphics.BitmapFactory
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.view.WindowManager
import android.widget.Button
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView
import java.io.BufferedInputStream
import java.io.DataInputStream
import java.net.Inet4Address
import java.net.InetAddress
import java.net.NetworkInterface
import java.net.ServerSocket
import java.net.Socket
import java.security.SecureRandom
import java.util.concurrent.atomic.AtomicBoolean

class MainActivity : Activity() {
    private val port = 5000
    private val running = AtomicBoolean(false)
    @Volatile private var server: ServerSocket? = null
    @Volatile private var client: Socket? = null
    private lateinit var status: TextView
    private lateinit var connection: TextView
    private lateinit var preview: ImageView
    private lateinit var start: Button
    private lateinit var stop: Button
    private val pin by lazy { (100000 + SecureRandom().nextInt(900000)).toString() }

    private val bg = Color.rgb(7, 13, 27)
    private val panel = Color.rgb(19, 30, 52)
    private val blue = Color.rgb(25, 132, 255)
    private val muted = Color.rgb(177, 192, 218)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        buildUi()
        refreshConnection()
    }

    private fun buildUi() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(18), dp(20), dp(16))
            setBackgroundColor(bg)
        }
        root.addView(text("ВИРТУАЛЬНЫЙ МОНИТОР", 22f, Color.WHITE, true))
        root.addView(text("SAMSUNG GALAXY S9 · РАСШИРЕННЫЙ ЭКРАН", 11f, muted, true))

        status = text("●  ОСТАНОВЛЕН", 15f, Color.rgb(255, 190, 80), true)
        status.setPadding(0, dp(12), 0, dp(7))
        root.addView(status)

        connection = text("", 14f, muted)
        val info = panel()
        info.addView(connection)
        root.addView(info)

        val actions = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        start = button("▶  Запустить", blue) { startReceiver() }
        stop = button("■  Остановить", Color.rgb(60, 75, 100)) { stopReceiver() }
        stop.isEnabled = false
        actions.addView(start, LinearLayout.LayoutParams(0, dp(48), 1f).apply { rightMargin = dp(6) })
        actions.addView(stop, LinearLayout.LayoutParams(0, dp(48), 1f).apply { leftMargin = dp(6) })
        root.addView(actions, LinearLayout.LayoutParams(-1, dp(48)).apply { topMargin = dp(10) })

        root.addView(text("ПРЕДПРОСМОТР ВИРТУАЛЬНОГО ДИСПЛЕЯ", 10f, muted, true).apply {
            setPadding(0, dp(12), 0, dp(5))
        })
        preview = ImageView(this).apply {
            setBackgroundColor(Color.BLACK)
            scaleType = ImageView.ScaleType.FIT_CENTER
            contentDescription = "Рабочий стол Windows"
        }
        root.addView(preview, LinearLayout.LayoutParams(-1, 0, 1f))
        root.addView(text("Оставьте приложение открытым и подключите компьютер к той же Wi-Fi сети.", 11f, muted))
        setContentView(root)
    }

    private fun refreshConnection() {
        val address = localIp() ?: "IP не найден"
        connection.text = "АДРЕС ТЕЛЕФОНА\n$address:$port\n\nКОД ПОДКЛЮЧЕНИЯ\n$pin\n\nНа Windows выберите виртуальный дисплей и нажмите «Передавать на телефон»."
    }

    private fun startReceiver() {
        if (!running.compareAndSet(false, true)) return
        start.isEnabled = false
        stop.isEnabled = true
        status.text = "●  ЗАПУСК…"
        Thread({
            try {
                val listener = ServerSocket(port, 1, InetAddress.getByName("0.0.0.0"))
                server = listener
                runOnUiThread { status.text = "●  ОЖИДАНИЕ WINDOWS" }
                while (running.get()) {
                    val accepted = listener.accept()
                    client = accepted
                    receiveFrames(accepted)
                    client = null
                }
            } catch (e: Exception) {
                if (running.get()) {
                    runOnUiThread { status.text = "ОШИБКА: ${e.message ?: "приёмник"}" }
                }
            } finally {
                running.set(false)
                try { server?.close() } catch (_: Exception) {}
                server = null
                client = null
                runOnUiThread {
                    start.isEnabled = true
                    stop.isEnabled = false
                    if (status.text.startsWith("●")) status.text = "●  ОСТАНОВЛЕН"
                }
            }
        }, "virtual-display-listener").apply { isDaemon = true; start() }
    }

    private fun receiveFrames(socket: Socket) {
        socket.use { peer ->
            peer.tcpNoDelay = true
            val input = DataInputStream(BufferedInputStream(peer.getInputStream()))
            val supplied = readPin(input)
            if (supplied != pin) {
                runOnUiThread { status.text = "●  НЕВЕРНЫЙ КОД" }
                return
            }
            runOnUiThread { status.text = "●  ВИРТУАЛЬНЫЙ ДИСПЛЕЙ ПОДКЛЮЧЁН" }
            while (running.get() && !peer.isClosed) {
                val length = try { input.readInt() } catch (_: Exception) { break }
                if (length !in 1..8_388_608) break
                val frame = ByteArray(length)
                try { input.readFully(frame) } catch (_: Exception) { break }
                val bitmap = BitmapFactory.decodeByteArray(frame, 0, frame.size) ?: continue
                runOnUiThread { preview.setImageBitmap(bitmap) }
            }
            if (running.get()) {
                runOnUiThread { status.text = "●  ОЖИДАНИЕ ПОВТОРНОГО ПОДКЛЮЧЕНИЯ" }
            }
        }
    }

    private fun readPin(input: DataInputStream): String {
        val value = StringBuilder()
        while (value.length < 32) {
            val b = input.read()
            if (b < 0 || b == 10) break
            if (b != 13) value.append(b.toChar())
        }
        return value.toString()
    }

    private fun stopReceiver() {
        if (!running.getAndSet(false)) return
        try { client?.close() } catch (_: Exception) {}
        try { server?.close() } catch (_: Exception) {}
        client = null
        server = null
        preview.setImageDrawable(null)
        status.text = "●  ОСТАНОВЛЕН"
        start.isEnabled = true
        stop.isEnabled = false
    }

    private fun localIp(): String? {
        return try {
            val interfaces = NetworkInterface.getNetworkInterfaces()
            while (interfaces.hasMoreElements()) {
                val network = interfaces.nextElement()
                val addresses = network.inetAddresses
                while (addresses.hasMoreElements()) {
                    val a = addresses.nextElement()
                    if (a is Inet4Address && !a.isLoopbackAddress && !a.isLinkLocalAddress) return a.hostAddress
                }
            }
            null
        } catch (_: Exception) { null }
    }

    private fun text(value: String, size: Float, color: Int, bold: Boolean = false) =
        TextView(this).apply {
            text = value
            textSize = size
            setTextColor(color)
            if (bold) typeface = Typeface.DEFAULT_BOLD
            setPadding(0, dp(3), 0, dp(4))
        }

    private fun panel() = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        setPadding(dp(16), dp(10), dp(16), dp(10))
        background = GradientDrawable().apply {
            setColor(panel)
            cornerRadius = dp(17).toFloat()
            setStroke(dp(1), Color.rgb(50, 70, 105))
        }
        layoutParams = LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(8) }
    }

    private fun button(title: String, color: Int, click: () -> Unit) =
        Button(this).apply {
            text = title
            isAllCaps = false
            textSize = 14f
            setTextColor(Color.WHITE)
            background = GradientDrawable().apply {
                setColor(color)
                cornerRadius = dp(16).toFloat()
            }
            setOnClickListener { click() }
        }

    private fun dp(value: Int) = (value * resources.displayMetrics.density).toInt()

    override fun onDestroy() {
        stopReceiver()
        super.onDestroy()
    }
}

import { Controller } from "@hotwired/stimulus"
import { createConsumer } from "@rails/actioncable"

export default class extends Controller {
  static targets = [ "logList", "logPanel", "liveIndicator" ]

  static values = {
    slug: String,
    url: String,
    afterId: { type: Number, default: 0 }
  }

  connect() {
    this.subscribe()
    this.showLiveIndicator()

    if (this.hasUrlValue) {
      this.syncOnce()
    }
  }

  disconnect() {
    this.unsubscribe()
  }

  subscribe() {
    if (this.subscription || !this.hasSlugValue) return

    this.consumer = createConsumer()
    this.subscription = this.consumer.subscriptions.create(
      { channel: "ApiAccessChannel", slug: this.slugValue },
      { received: (data) => this.handleMessage(data) }
    )
  }

  unsubscribe() {
    if (this.subscription) {
      this.subscription.unsubscribe()
      this.subscription = null
    }
    if (this.consumer) {
      this.consumer.disconnect()
      this.consumer = null
    }
    this.hideLiveIndicator()
  }

  handleMessage(data) {
    if (data.type === "log") {
      this.appendLogs([ data.log ])
    }
  }

  async syncOnce() {
    try {
      const response = await fetch(this.buildUrl(), {
        headers: {
          Accept: "application/json",
          "X-Requested-With": "XMLHttpRequest"
        },
        credentials: "same-origin",
        cache: "no-store"
      })

      if (!response.ok) return

      const payload = await response.json()
      this.appendLogs(payload.logs || [])
    } catch (_error) {
      // Initial sync is best-effort; live updates come from Action Cable.
    }
  }

  buildUrl() {
    const url = new URL(this.urlValue, window.location.origin)
    if (this.afterIdValue > 0) {
      url.searchParams.set("after_id", this.afterIdValue)
    }
    return url.toString()
  }

  appendLogs(logs) {
    if (!this.hasLogListTarget || logs.length === 0) return

    this.clearEmptyState()

    logs.forEach((log) => {
      if (this.logListTarget.querySelector(`[data-log-id="${log.id}"]`)) return
      this.logListTarget.appendChild(this.buildLogRow(log))
      this.afterIdValue = Math.max(this.afterIdValue, log.id)
    })

    this.trimOldEntries()
    this.scrollToBottom()
  }

  trimOldEntries() {
    const rows = this.logListTarget.querySelectorAll("[data-log-id]")
    const maxRows = 200
    if (rows.length <= maxRows) return

    Array.from(rows)
      .slice(0, rows.length - maxRows)
      .forEach((row) => row.remove())
  }

  clearEmptyState() {
    const empty = this.logListTarget.querySelector("[data-api-access-empty]")
    if (empty) empty.remove()
  }

  buildLogRow(log) {
    const item = document.createElement("li")
    item.className = `discovery-log-entry discovery-log-entry--${log.level}`
    item.dataset.logId = log.id

    const time = document.createElement("time")
    time.className = "discovery-log-time"
    time.dateTime = log.created_at
    time.textContent = this.formatTimestamp(log.created_at)

    const badge = document.createElement("span")
    badge.className = `badge discovery-log-badge discovery-log-badge--${log.level}`
    badge.textContent = log.http_status || log.event_type

    const message = document.createElement("span")
    message.className = "discovery-log-message"
    message.textContent = log.message

    item.append(time, badge, message)

    const meta = []
    if (log.session_subject) meta.push(log.session_subject)
    if (log.platform_key_prefix) meta.push(`key ${log.platform_key_prefix}…`)
    if (log.client_ip) meta.push(log.client_ip)

    if (meta.length > 0) {
      const details = document.createElement("span")
      details.className = "discovery-log-link"
      details.textContent = meta.join(" · ")
      item.appendChild(details)
    }

    return item
  }

  scrollToBottom() {
    if (!this.hasLogPanelTarget) return
    this.logPanelTarget.scrollTop = this.logPanelTarget.scrollHeight
  }

  showLiveIndicator() {
    if (this.hasLiveIndicatorTarget) {
      this.liveIndicatorTarget.classList.remove("hidden")
    }
  }

  hideLiveIndicator() {
    if (this.hasLiveIndicatorTarget) {
      this.liveIndicatorTarget.classList.add("hidden")
    }
  }

  formatTimestamp(value) {
    return new Date(value).toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit"
    })
  }
}

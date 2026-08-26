import { Controller } from "@hotwired/stimulus"
import { createConsumer } from "@rails/actioncable"

export default class extends Controller {
  static targets = [
    "statusBadge",
    "runStatus",
    "startButton",
    "logList",
    "logPanel",
    "liveIndicator",
    "errorAlert",
    "errorMessage"
  ]

  static values = {
    runId: Number,
    url: String,
    active: Boolean,
    afterId: { type: Number, default: 0 }
  }

  connect() {
    if (this.hasUrlValue) {
      this.syncOnce()
    }

    if (this.activeValue && this.hasRunIdValue) {
      this.subscribe()
      this.showLiveIndicator()
      this.startPolling()
    }
  }

  disconnect() {
    this.stopPolling()
    this.unsubscribe()
  }

  subscribe() {
    if (this.subscription) return

    this.consumer = createConsumer()
    this.subscription = this.consumer.subscriptions.create(
      { channel: "DiscoveryRunChannel", run_id: this.runIdValue },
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
    switch (data.type) {
      case "log":
        this.appendLogs([ data.log ])
        break
      case "status":
        this.applyStatus(data)
        break
      default:
        break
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

      const contentType = response.headers.get("content-type") || ""
      if (!contentType.includes("application/json")) return

      const payload = await response.json()
      this.appendLogs(payload.logs || [])

      if (this.activeValue) {
        this.applyStatus(payload)
      }
    } catch (_error) {
      // Polling is best-effort; live updates prefer Action Cable when connected.
    }
  }

  buildUrl() {
    const url = new URL(this.urlValue, window.location.origin)
    if (this.afterIdValue > 0) {
      url.searchParams.set("after_id", this.afterIdValue)
    }
    return url.toString()
  }

  applyStatus(payload) {
    this.updateStatus(payload)

    if (payload.active) {
      this.activeValue = true
      if (this.hasRunIdValue && !this.subscription) {
        this.subscribe()
      }
      this.startPolling()
      this.showLiveIndicator()
      return
    }

    this.activeValue = false
    this.stopPolling()
    this.hideLiveIndicator()
  }

  updateStatus(payload) {
    if (this.hasStatusBadgeTarget && payload.target_status) {
      this.statusBadgeTarget.textContent = payload.target_status
      this.statusBadgeTarget.className = `badge text-sm ${this.badgeClass(payload.target_status)}`
    }

    if (this.hasRunStatusTarget && payload.run_status) {
      const started = payload.started_at ? ` (started ${this.formatTimestamp(payload.started_at)})` : ""
      this.runStatusTarget.textContent = `${payload.run_status}${started}`
    }

    if (this.hasStartButtonTarget) {
      this.startButtonTarget.classList.toggle("hidden", payload.active)
    }

    if (this.hasErrorAlertTarget && this.hasErrorMessageTarget) {
      if (payload.error_message) {
        this.errorMessageTarget.textContent = payload.error_message
        this.errorAlertTarget.classList.remove("hidden")
      } else {
        this.errorAlertTarget.classList.add("hidden")
      }
    }
  }

  appendLogs(logs) {
    if (!this.hasLogListTarget || logs.length === 0) return

    this.clearEmptyState()

    logs.forEach((log) => {
      if (this.logListTarget.querySelector(`[data-log-id="${log.id}"]`)) return
      this.logListTarget.appendChild(this.buildLogRow(log))
      this.afterIdValue = Math.max(this.afterIdValue, log.id)
    })

    this.scrollToBottom()
  }

  clearEmptyState() {
    const empty = this.logListTarget.querySelector("[data-discovery-stream-empty]")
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
    badge.textContent = log.event_type

    const message = document.createElement("span")
    message.className = "discovery-log-message"
    message.textContent = log.message

    item.append(time, badge, message)

    if (log.page_url) {
      const link = document.createElement("a")
      link.className = "discovery-log-link"
      link.href = log.page_url
      link.target = "_blank"
      link.rel = "noopener"
      link.textContent = log.page_url
      item.appendChild(link)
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

  badgeClass(status) {
    switch (status) {
      case "ready":
        return "badge-success"
      case "blocked":
        return "badge-warning"
      case "discovering":
        return "badge-primary"
      case "failed":
        return "badge-danger"
      default:
        return "badge-secondary"
    }
  }

  formatTimestamp(value) {
    return new Date(value).toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit"
    })
  }

  startPolling() {
    if (this.pollTimer || !this.hasUrlValue) return

    this.pollTimer = window.setInterval(() => {
      if (this.element.isConnected && this.activeValue) {
        this.syncOnce()
      } else {
        this.stopPolling()
      }
    }, 2000)
  }

  stopPolling() {
    if (!this.pollTimer) return
    window.clearInterval(this.pollTimer)
    this.pollTimer = null
  }
}

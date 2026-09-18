require "active_support/core_ext/integer/time"

Rails.application.configure do
  # Settings specified here will take precedence over those in config/application.rb.

  # Code is not reloaded between requests.
  config.enable_reloading = false

  # Eager load code on boot for better performance and memory savings (ignored by Rake tasks).
  config.eager_load = true

  # Full error reports are disabled.
  config.consider_all_requests_local = false

  # Turn on fragment caching in view templates.
  config.action_controller.perform_caching = true

  # Cache assets for far-future expiry since they are all digest stamped.
  config.public_file_server.headers = { "cache-control" => "public, max-age=#{1.year.to_i}" }

  # Store uploaded files on the local file system (see config/storage.yml for options).
  config.active_storage.service = :local

  # Ignore encrypted credentials at runtime; SECRET_KEY_BASE comes from the environment.
  config.require_master_key = false

  ssl_enabled = ENV.fetch("FORCE_SSL", "true") != "false"
  platform_host = ENV.fetch("PLATFORM_HOST", "app.localhost")

  # Assume all access to the app is happening through a SSL-terminating reverse proxy.
  config.assume_ssl = ssl_enabled

  # Force all access to the app over SSL, use Strict-Transport-Security, and use secure cookies.
  config.force_ssl = ssl_enabled
  config.ssl_options = { redirect: { exclude: ->(request) { request.path == "/up" } } }

  # Log to STDOUT with the current request id as a default log tag.
  config.log_tags = [ :request_id ]
  config.logger   = ActiveSupport::TaggedLogging.logger(STDOUT)

  # Change to "debug" to log everything (including potentially personally-identifiable information!).
  config.log_level = ENV.fetch("RAILS_LOG_LEVEL", "info")

  # Prevent health checks from clogging up the logs.
  config.silence_healthcheck_path = "/up"

  # Don't log any deprecations.
  config.active_support.report_deprecations = false

  config.cache_store = :redis_cache_store, { url: ENV.fetch("REDIS_URL", "redis://localhost:6379/0") }

  # Ignore bad email addresses and do not raise delivery errors.
  # config.action_mailer.raise_delivery_errors = false

  config.action_mailer.default_url_options = {
    host: platform_host,
    protocol: ssl_enabled ? "https" : "http"
  }

  # Enable locale fallbacks for I18n (makes lookups for any locale fall back to
  # the I18n.default_locale when a translation cannot be found).
  config.i18n.fallbacks = true

  # Do not dump schema after migrations.
  config.active_record.dump_schema_after_migration = false

  # Only use :id for inspections when inspecting records.
  config.active_record.attributes_for_inspect = [ :id ]

  config.hosts << platform_host
  config.hosts << "platform"
  config.host_authorization = { exclude: ->(request) { request.path == "/up" } }

  cable_scheme = ssl_enabled ? "wss" : "ws"
  config.action_cable.url = ENV["ACTION_CABLE_URL"].presence || "#{cable_scheme}://#{platform_host}/cable"
  config.action_cable.allowed_request_origins = [
    %r{\Ahttps?://#{Regexp.escape(platform_host)}(?::\d+)?\z}
  ]
end

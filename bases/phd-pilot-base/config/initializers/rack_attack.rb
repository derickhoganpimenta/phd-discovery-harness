# frozen_string_literal: true

# Rate limits similar to a production membership portal: protect sign-in,
# throttle abusive traffic, and cap write-heavy request bursts per IP.
class Rack::Attack
  self.enabled = ActiveModel::Type::Boolean.new.cast(
    ENV.fetch("RACK_ATTACK_ENABLED", !Rails.env.test?)
  )

  # Use the Rails cache store so limits survive multi-process servers when caching is enabled.
  Rack::Attack.cache.store = Rails.cache

  safelist("health check") do |req|
    req.path == "/up"
  end

  if Rails.env.development?
    safelist("local traffic in development") do |req|
      %w[127.0.0.1 ::1].include?(req.ip)
    end
  end

  throttle("requests/ip", limit: 300, period: 5.minutes) do |req|
    req.ip unless req.path.start_with?("/assets")
  end

  throttle("logins/ip", limit: 5, period: 20.seconds) do |req|
    req.ip if req.path == "/session" && req.post?
  end

  throttle("logins/email", limit: 10, period: 1.hour) do |req|
    if req.path == "/session" && req.post?
      req.params["email"].to_s.strip.downcase.presence
    end
  end

  throttle("mutations/ip", limit: 30, period: 1.minute) do |req|
    if req.post? || req.patch? || req.put? || req.delete?
      req.ip unless req.path == "/session"
    end
  end

  throttle("searches/ip", limit: 30, period: 1.minute) do |req|
    req.ip if req.get? && req.path == "/members" && req.params["q"].present?
  end

  self.throttled_responder = lambda do |request|
    match_data = request.env["rack.attack.match_data"]
    now = match_data[:epoch_time]
    retry_after = match_data[:period] - (now % match_data[:period])

    headers = {
      "Content-Type" => "text/html; charset=utf-8",
      "Retry-After" => retry_after.to_s
    }

    if request.path == "/session" && request.post?
      headers["Location"] = "/session/new?rate_limited=1"
      return [ 429, headers, [ "" ] ]
    end

    body = Rails.public_path.join("429.html").read
    [ 429, headers, [ body ] ]
  end

  ActiveSupport::Notifications.subscribe("throttle.rack_attack") do |_name, _start, _finish, _id, payload|
    request = payload[:request]
    Rails.logger.warn(
      "[Rack::Attack] Throttled #{request.env['rack.attack.matched']} " \
      "for #{request.ip} #{request.request_method} #{request.path}"
    )
  end
end

# frozen_string_literal: true

require "json"
require "net/http"
require "cgi"
require "securerandom"

class GeneratedApiSmoke
  Check = Struct.new(:name, :ok, :detail, keyword_init: true)

  READ_TIMEOUT = 60
  OPEN_TIMEOUT = 10

  def self.run!(target_system, gateway_url: ENV.fetch("GATEWAY_URL", "http://gateway:5000"), browsers: nil)
    new(target_system, gateway_url: gateway_url, browsers: browsers).run
  end

  def initialize(target_system, gateway_url:, browsers: nil)
    @target = target_system
    @gateway_url = gateway_url.to_s.chomp("/")
    @token = nil
    @browsers = Array(browsers.presence || ENV.fetch("SMOKE_BROWSERS", "chromium,chrome").split(",")).map { |name| name.strip.downcase }.uniq
    @browsers = %w[chromium chrome] if @browsers.empty?
  end

  def run
    checks = []
    checks << check("target_ready") { expect(@target.ready?, "status=#{@target.status}") }
    checks << check("generated_api") { expect(@target.active_generated_api.present?, "missing GeneratedApi") }

    checks << http_check("openapi.json", :get, "/#{@target.slug}/openapi.json") do |status, body|
      paths = body.is_a?(Hash) ? body.dig("paths") : nil
      expect(status == 200 && paths.is_a?(Hash) && paths.any?, "status=#{status} paths=#{paths&.size}")
    end

    checks << http_check("docs", :get, "/#{@target.slug}/docs") do |status, _body|
      expect(status == 200, "status=#{status}")
    end

    checks << http_check("postman.json", :get, "/#{@target.slug}/postman.json") do |status, body|
      expect(status == 200 && body.is_a?(Hash) && body["item"].present?, "status=#{status}")
    end

    checks << http_check("members_requires_session", :get, "/#{@target.slug}/v1/members") do |status, _body|
      expect(status.between?(400, 499), "expected 4xx without token, got #{status}")
    end

    @browsers.each do |channel|
      @token = nil
      checks.concat(browser_cycle(channel))
    end

    {
      slug: @target.slug,
      ok: checks.all?(&:ok),
      browsers: @browsers,
      checks: checks.map { |check| { name: check.name, ok: check.ok, detail: check.detail } }
    }
  end

  private

  def browser_cycle(channel)
    checks = []
    checks << http_check("#{channel}.session", :post, "/#{@target.slug}/v1/session",
                         json: { email: "operator@pilot.local", password: "password123", browser_channel: channel }) do |status, body|
      @token = body.is_a?(Hash) ? body["token"] : nil
      reported = body.is_a?(Hash) ? body["browser_channel"].to_s : ""
      expect(
        status == 200 && @token.to_s.start_with?("#{@target.slug}:") && reported == channel,
        "status=#{status} channel=#{reported} body=#{body.inspect[0, 220]}"
      )
    end
    checks.concat(crud_checks(channel)) if @token
    checks
  end

  def crud_checks(channel)
    stamp = SecureRandom.hex(4)
    email = "smoke-#{stamp}@pilot.local"
    phone = "555-#{stamp}"
    updated_phone = "555-#{stamp}-upd"
    title = "Smoke Class #{stamp}"
    updated_title = "#{title} Updated"
    starts_at = (Time.now.utc + 7.days).strftime("%Y-%m-%dT%H:%M:%S")
    ends_at = (Time.now.utc + 7.days + 1.hour).strftime("%Y-%m-%dT%H:%M:%S")
    member_id = nil
    class_id = nil
    checks = []

    checks << http_check("#{channel}.member_create", :post, "/#{@target.slug}/v1/members", token: @token, json: {
      first_name: "Smoke",
      last_name: "Tester",
      email: email,
      phone: phone,
      status: "active"
    }) do |status, body|
      member_id = record_id(body, "member")
      expect(status.between?(200, 299) && member_id.present?, "status=#{status} body=#{body.inspect[0, 240]}")
    end

    checks << http_check("#{channel}.member_read_search", :get, members_query_path(email, "#{channel}-after-create"), token: @token) do |status, body|
      members = Array(body.is_a?(Hash) ? body["members"] : nil)
      hit = members.find { |row| row["email"].to_s.downcase == email }
      member_id ||= hit&.fetch("id", nil)
      expect(
        status == 200 && hit.present? && hit["phone"].to_s.include?(stamp),
        "status=#{status} count=#{members.size} hit=#{hit.inspect}"
      )
    end

    if member_id
      checks << http_check("#{channel}.member_read_detail", :get, "/#{@target.slug}/v1/members/#{member_id}", token: @token) do |status, body|
        blob = body.to_json.downcase
        expect(status == 200 && blob.include?(email), "status=#{status} body=#{blob[0, 220]}")
      end

      checks << http_check("#{channel}.member_update", :patch, "/#{@target.slug}/v1/members/#{member_id}", token: @token, json: {
        first_name: "Smoke",
        last_name: "Tester",
        email: email,
        phone: updated_phone,
        status: "active"
      }) do |status, body|
        blob = body.to_json
        expect(status.between?(200, 299) && blob.include?(updated_phone), "status=#{status} body=#{blob[0, 240]}")
      end

      checks << http_check("#{channel}.member_read_after_update", :get, members_query_path(email, "#{channel}-after-update"), token: @token) do |status, body|
        members = Array(body.is_a?(Hash) ? body["members"] : nil)
        hit = members.find { |row| row["email"].to_s.downcase == email }
        expect(status == 200 && hit && hit["phone"].to_s == updated_phone, "status=#{status} hit=#{hit.inspect}")
      end
    end

    checks << http_check("#{channel}.class_create", :post, "/#{@target.slug}/v1/class_sessions", token: @token, json: {
      title: title,
      description: "Generated API smoke class",
      starts_at: starts_at,
      ends_at: ends_at,
      capacity: 8
    }) do |status, body|
      class_id = record_id(body, "class_session")
      expect(status.between?(200, 299) && class_id.present?, "status=#{status} body=#{body.inspect[0, 240]}")
    end

    if class_id.blank?
      checks << http_check("#{channel}.class_read_fallback", :get, "/#{@target.slug}/v1/class_sessions?_smoke=#{stamp}-#{channel}-created", token: @token) do |status, body|
        rows = Array(body.is_a?(Hash) ? body["class_sessions"] : nil)
        hit = rows.find { |row| row["title"].to_s.include?(stamp) }
        class_id = hit&.fetch("id", nil)
        expect(status == 200 && class_id.present?, "status=#{status} titles=#{rows.map { |row| row['title'] }.inspect}")
      end
    end

    if class_id
      checks << http_check("#{channel}.class_update", :patch, "/#{@target.slug}/v1/class_sessions/#{class_id}", token: @token, json: {
        title: updated_title,
        description: "Generated API smoke class updated",
        starts_at: starts_at,
        ends_at: ends_at,
        capacity: 8
      }) do |status, body|
        blob = body.to_json
        expect(status.between?(200, 299) && blob.include?(updated_title), "status=#{status} body=#{blob[0, 240]}")
      end

      checks << http_check("#{channel}.class_delete_cancel", :patch, "/#{@target.slug}/v1/class_sessions/#{class_id}/cancel", token: @token, json: {
        cancellation_reason: "smoke test cleanup",
        notify_members: false
      }) do |status, body|
        blob = body.to_json.downcase
        expect(status.between?(200, 299) && blob.include?("cancel"), "status=#{status} body=#{blob[0, 240]}")
      end

      checks << http_check("#{channel}.class_read_after_delete", :get, "/#{@target.slug}/v1/class_sessions?_smoke=#{stamp}-#{channel}-cancelled", token: @token) do |status, body|
        rows = Array(body.is_a?(Hash) ? body["class_sessions"] : nil)
        hit = rows.find { |row| row["id"].to_s == class_id.to_s || row["title"].to_s.include?(stamp) }
        expect(
          status == 200 && hit && hit["status"].to_s == "cancelled",
          "status=#{status} hit=#{hit.inspect}"
        )
      end
    end

    checks
  end

  def check(name)
    ok, detail = yield
    Check.new(name: name, ok: ok, detail: detail)
  rescue StandardError => e
    Check.new(name: name, ok: false, detail: e.message)
  end

  def http_check(name, method, path, json: nil, token: nil)
    check(name) do
      status, body = request(method, path, json: json, token: token)
      yield(status, body)
    end
  end

  def expect(condition, detail)
    [ condition, condition ? "ok" : detail ]
  end

  def members_query_path(email, tag)
    "/#{@target.slug}/v1/members?q=#{CGI.escape(email)}&_smoke=#{tag}"
  end

  def record_id(body, resource)
    return unless body.is_a?(Hash)

    body["id"] ||
      body.dig(resource, "id") ||
      body.dig(resource.pluralize, "id") ||
      body["url"].to_s[%r{/(\d+)(?:/|\z)}, 1]
  end

  def request(method, path, json: nil, token: nil)
    uri = URI("#{@gateway_url}#{path}")
    http_class = {
      get: Net::HTTP::Get,
      post: Net::HTTP::Post,
      patch: Net::HTTP::Patch,
      put: Net::HTTP::Put,
      delete: Net::HTTP::Delete
    }.fetch(method)

    request = http_class.new(uri)
    request["Accept"] = "application/json"
    request["Authorization"] = "Bearer #{token}" if token
    if json
      request["Content-Type"] = "application/json"
      request.body = json.to_json
    end

    response = Net::HTTP.start(uri.host, uri.port, use_ssl: uri.scheme == "https",
                                open_timeout: OPEN_TIMEOUT, read_timeout: READ_TIMEOUT) do |http|
      http.request(request)
    end

    parsed = JSON.parse(response.body) rescue response.body.to_s
    [ response.code.to_i, parsed ]
  end
end

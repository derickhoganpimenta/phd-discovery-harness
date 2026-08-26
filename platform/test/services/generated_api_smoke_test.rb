# frozen_string_literal: true

require "test_helper"

class GeneratedApiSmokeTest < ActiveSupport::TestCase
  test "run reports success for chromium and chrome CRUD against a stub gateway" do
    target = target_systems(:one)
    smoke = GeneratedApiSmoke.new(target, gateway_url: "http://gateway.test", browsers: %w[chromium chrome])
    stub = FakeGeneratedGateway.new(slug: target.slug)
    smoke.define_singleton_method(:request) do |method, path, json: nil, token: nil|
      stub.call(method, path, json: json, token: token)
    end

    result = smoke.run

    assert result[:ok], result[:checks].inspect
    assert_equal %w[chromium chrome], result[:browsers]
    names = result[:checks].map { |check| check[:name] }
    assert_includes names, "chromium.member_create"
    assert_includes names, "chrome.class_delete_cancel"
  end

  test "run fails when target is not ready" do
    target = target_systems(:custom)
    smoke = GeneratedApiSmoke.new(target, gateway_url: "http://gateway.test", browsers: %w[chromium])
    smoke.define_singleton_method(:request) { |_method, _path, json: nil, token: nil| [ 503, { "error" => "down" } ] }

    result = smoke.run

    refute result[:ok]
    ready = result[:checks].find { |check| check[:name] == "target_ready" }
    assert_not ready[:ok]
  end
end

class GeneratedApiSmokeSeederTest < ActiveSupport::TestCase
  test "creates a ready target with generated API" do
    target = GeneratedApiSmokeSeeder.run!(url: "http://smoke-target.example:3000")

    assert_equal "smoke-pilot", target.slug
    assert target.ready?
    assert_equal "spa", target.ui_surface_hint
    assert target.active_generated_api.present?
    assert target.active_generated_api.runtime_manifest.dig("operations", "member.create").present?
  end
end

class FakeGeneratedGateway
  def initialize(slug:)
    @slug = slug
    @members = {}
    @classes = {}
    @next_member = 1
    @next_class = 1
  end

  def call(method, path, json: nil, token: nil)
    json = (json || {}).to_h.transform_keys(&:to_s)
    path_only, query = path.split("?", 2)
    params = Rack::Utils.parse_query(query.to_s)

    return [ 200, { "paths" => { "/members" => {} } } ] if method == :get && path_only == "/#{@slug}/openapi.json"
    return [ 200, "<html>docs</html>" ] if method == :get && path_only == "/#{@slug}/docs"
    return [ 200, { "item" => [ { "name" => "members" } ] } ] if method == :get && path_only == "/#{@slug}/postman.json"

    if method == :get && path_only == "/#{@slug}/v1/members" && token.nil?
      return [ 401, { "error" => "target session required" } ]
    end

    if method == :post && path_only == "/#{@slug}/v1/session"
      channel = json["browser_channel"]
      return [ 200, { "token" => "#{@slug}:operator@pilot.local:#{channel}", "browser_channel" => channel } ]
    end

    return [ 401, { "error" => "unauthorized" } ] if token.blank?

    case [ method, path_only ]
    when [ :post, "/#{@slug}/v1/members" ]
      row = json.merge("id" => @next_member)
      @members[@next_member] = row
      @next_member += 1
      return [ 201, row ]
    when [ :get, "/#{@slug}/v1/members" ]
      rows = @members.values
      q = params["q"].to_s.downcase
      rows = rows.select { |row| row["email"].to_s.downcase == q } if q.present?
      return [ 200, { "members" => rows } ]
    when [ :post, "/#{@slug}/v1/class_sessions" ]
      row = json.merge("id" => @next_class, "status" => "scheduled")
      @classes[@next_class] = row
      @next_class += 1
      return [ 201, row ]
    when [ :get, "/#{@slug}/v1/class_sessions" ]
      return [ 200, { "class_sessions" => @classes.values } ]
    end

    if (match = path_only.match(%r{/v1/members/(\d+)$}))
      id = match[1].to_i
      row = @members[id]
      return [ 404, { "error" => "missing" } ] unless row
      if method == :get
        return [ 200, row ]
      elsif method == :patch
        row.merge!(json)
        return [ 200, row ]
      end
    end

    if (match = path_only.match(%r{/v1/class_sessions/(\d+)/cancel$})) && method == :patch
      id = match[1].to_i
      row = @classes[id]
      return [ 404, { "error" => "missing" } ] unless row
      row["status"] = "cancelled"
      return [ 200, row.merge("cancellation_reason" => json["cancellation_reason"]) ]
    end

    if (match = path_only.match(%r{/v1/class_sessions/(\d+)$})) && method == :patch
      id = match[1].to_i
      row = @classes[id]
      return [ 404, { "error" => "missing" } ] unless row
      row.merge!(json)
      return [ 200, row ]
    end

    [ 404, { "error" => "unhandled #{method} #{path}" } ]
  end
end

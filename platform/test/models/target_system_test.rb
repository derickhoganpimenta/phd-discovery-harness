# frozen_string_literal: true

require "test_helper"

class TargetSystemTest < ActiveSupport::TestCase
  test "valid target" do
    assert target_systems(:one).valid?
  end

  test "normalizes url on create" do
    target = TargetSystem.new(
      name: "Normalize Test",
      normalized_url: "http://localhost:5000/",
      owner: users(:one)
    )
    assert target.valid?
    assert_equal "http://localhost:5000", target.normalized_url
  end

  test "allows target without login credentials" do
    target = TargetSystem.new(
      name: "Public Portal",
      normalized_url: "http://localhost:5010",
      owner: users(:one)
    )
    assert target.valid?
  end

  test "requires login url when credentials are partially configured" do
    target = TargetSystem.new(
      name: "Partial Auth",
      normalized_url: "http://localhost:5011",
      target_login_email: "admin@example.com",
      owner: users(:one)
    )
    assert_not target.valid?
    assert_includes target.errors[:target_login_password], "can't be blank when target login is configured"
    assert_includes target.errors[:target_login_url], "can't be blank when target login is configured"
  end

  test "generates slug from host when blank" do
    target = TargetSystem.create!(
      name: "Auto Slug",
      normalized_url: "http://demo.example.com",
      owner: users(:one)
    )
    assert_equal "demo-example-com", target.slug
  end

  test "requires custom_api_host when custom api host mode" do
    target = TargetSystem.new(
      name: "Custom Missing Host",
      normalized_url: "http://localhost:3010",
      owner: users(:one),
      api_host_mode: :custom
    )
    assert_not target.valid?
    assert_includes target.errors[:custom_api_host], "can't be blank"
  end

  test "encrypts credentials" do
    target = TargetSystem.create!(
      name: "Encrypted Target",
      normalized_url: "http://localhost:3020",
      target_login_email: "secret@example.com",
      target_login_password: "top-secret",
      target_login_url: "http://localhost:3020/session/new",
      owner: users(:one)
    )

    reloaded = TargetSystem.find(target.id)
    assert_equal "secret@example.com", reloaded.target_login_email
    assert_equal "top-secret", reloaded.target_login_password
  end

  test "browser_channel defaults to chromium" do
    target = TargetSystem.new(
      name: "Browser Default",
      normalized_url: "http://localhost:3030",
      owner: users(:one)
    )
    assert target.valid?
    assert target.chromium?
  end

  test "browser_channel accepts chrome" do
    target = TargetSystem.create!(
      name: "Chrome Target",
      normalized_url: "http://localhost:3031",
      owner: users(:one),
      browser_channel: :chrome
    )
    assert target.chrome?
    assert_equal "Google Chrome", target.browser_channel_label
  end

  test "browser_channel_label is Chromium by default" do
    target = TargetSystem.new(
      name: "Browser Default",
      normalized_url: "http://localhost:3032",
      owner: users(:one)
    )
    assert_equal "Chromium", target.browser_channel_label
  end

  test "resolved_discovery_config includes browser_channel" do
    target = target_systems(:one)
    assert_equal "chromium", target.resolved_discovery_config[:browser_channel]
  end

  test "api_base_url uses default host" do
    target = target_systems(:one)
    assert_includes target.api_base_url, "api.localhost"
    assert_includes target.api_base_url, "/pilot-app"
  end

  test "api_base_url uses https without port for public API_HOST" do
    previous_host = ENV["API_HOST"]
    previous_port = ENV["CADDY_PORT"]
    ENV["API_HOST"] = "api.example.test"
    ENV.delete("CADDY_PORT")
    begin
      assert_equal "https://api.example.test/pilot-app", target_systems(:one).api_base_url
    ensure
      ENV["API_HOST"] = previous_host if previous_host
      ENV.delete("API_HOST") unless previous_host
      ENV["CADDY_PORT"] = previous_port if previous_port
    end
  end

  test "api_base_url uses custom host when verified" do
    target = target_systems(:custom)
    target.update!(dns_verified_at: Time.current)
    assert target.api_base_url.start_with?("https://api.example.com/custom-app")
  end

  test "swagger_url points to docs endpoint" do
    target = target_systems(:one)
    assert_equal "#{target.api_base_url}/docs", target.swagger_url
  end

  test "postman_url points to postman json endpoint" do
    target = target_systems(:one)
    assert_equal "#{target.api_base_url}/postman.json", target.postman_url
  end

  test "postman_collection comes from runtime manifest" do
    target = target_systems(:one)
    collection = target.postman_collection
    assert_equal "Pilot API", collection.dig("info", "name")
  end

  test "dns_instructions include verification token" do
    target = target_systems(:custom)
    assert_includes target.dns_instructions, target.dns_verification_token
    assert_includes target.dns_instructions, target.custom_api_host
  end

  test "to_param returns slug" do
    assert_equal "pilot-app", target_systems(:one).to_param
  end

  test "active_generated_api returns latest published api" do
    target = target_systems(:one)
    assert_equal generated_apis(:one), target.active_generated_api
  end
end

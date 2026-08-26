# frozen_string_literal: true

require "test_helper"

class TargetSystemsControllerTest < ActionDispatch::IntegrationTest
  setup do
    @target = target_systems(:one)
    @run = discovery_runs(:one)
  end

  test "requires login" do
    get target_system_url(@target)
    assert_redirected_to new_session_url
  end

  test "show displays target details for owner" do
    sign_in_as users(:one)
    get target_system_url(@target)
    assert_response :success
    assert_match @target.name, response.body
    assert_match @target.slug, response.body
    assert_match @target.browser_channel_label, response.body
    assert_select "[data-controller='discovery-stream']"
    assert_select "[data-discovery-stream-run-id-value='#{@run.id}']"
    assert_select "meta[name='action-cable-url']"
    assert_select "[data-controller='api-access-stream']"
  end

  test "show denies access to non-owner" do
    sign_in_as users(:other)
    get target_system_url(@target)
    assert_redirected_to dashboard_url
  end

  test "discovery_status returns run and logs as json" do
    sign_in_as users(:one)
    log = DiscoveryRunLog.create!(
      discovery_run: @run,
      level: :info,
      event_type: "navigation",
      message: "Visited /members",
      page_url: "http://localhost:3000/members"
    )

    get discovery_status_target_system_url(@target), as: :json
    assert_response :success

    body = JSON.parse(response.body)
    assert_equal @run.id, body["run_id"]
    assert_equal "completed", body["run_status"]
    assert body["logs"].any? { |entry| entry["id"] == log.id }
  end

  test "discovery_status returns only logs after after_id" do
    sign_in_as users(:one)
    first = DiscoveryRunLog.create!(
      discovery_run: @run,
      level: :info,
      event_type: "login",
      message: "Starting browser exploration"
    )
    second = DiscoveryRunLog.create!(
      discovery_run: @run,
      level: :info,
      event_type: "navigation",
      message: "Visited /members"
    )

    get discovery_status_target_system_url(@target, after_id: first.id), as: :json
    body = JSON.parse(response.body)

    assert_equal [ second.id ], body["logs"].map { |entry| entry["id"] }
  end

  test "discovery_status denies non-owner" do
    sign_in_as users(:other)
    get discovery_status_target_system_url(@target), as: :json
    assert_redirected_to dashboard_url
  end

  test "new form offers chromium and chrome as radio options" do
    sign_in_as users(:one)
    get new_target_system_url
    assert_response :success
    assert_select "input[type=radio][name='target_system[browser_channel]'][value=chromium][checked]"
    assert_select "input[type=radio][name='target_system[browser_channel]'][value=chrome]"
    assert_match "Browser engine", response.body
    assert_match "Google Chrome", response.body
  end

  test "create registers target with browser_channel chrome" do
    sign_in_as users(:one)

    post target_systems_url, params: {
      target_system: {
        name: "Chrome Target",
        normalized_url: "http://localhost:3012",
        browser_channel: "chrome"
      }
    }

    created = TargetSystem.order(:id).last
    assert created.chrome?
    assert_redirected_to target_system_url(created)
  end

  test "update changes browser_channel" do
    sign_in_as users(:one)
    patch target_system_url(@target), params: {
      target_system: { browser_channel: "chrome" }
    }
    assert_redirected_to target_system_url(@target)
    assert @target.reload.chrome?
  end

  test "create registers target for current user" do
    sign_in_as users(:one)

    assert_difference "TargetSystem.count", 1 do
      post target_systems_url, params: {
        target_system: {
          name: "New Target",
          normalized_url: "http://localhost:3011",
          target_login_email: "admin@example.com",
          target_login_password: "secret",
          target_login_url: "http://localhost:3011/session/new"
        }
      }
    end

    created = TargetSystem.order(:id).last
    assert_equal users(:one), created.owner
    assert_redirected_to target_system_url(created)
  end

  test "download_postman sends collection json" do
    sign_in_as users(:one)
    get download_postman_target_system_url(@target)
    assert_response :success
    assert_equal "application/json", response.media_type
    body = JSON.parse(response.body)
    assert body["info"].present?
  end

  test "api_access_logs returns buffered logs" do
    sign_in_as users(:one)
    ApiAccessLogBuffer.clear!(@target.slug)
    ApiAccessLogBuffer.append(@target.slug, {
      "level" => "info",
      "event_type" => "api.request",
      "message" => "GET /pilot-app/v1/members → 200 (8ms)",
      "http_status" => 200
    })

    get api_access_logs_target_system_url(@target), as: :json
    assert_response :success
    body = JSON.parse(response.body)
    assert_equal 1, body["logs"].size
    assert_equal 200, body["logs"].first["http_status"]
  end

  test "update changes target attributes" do
    sign_in_as users(:one)
    patch target_system_url(@target), params: {
      target_system: { name: "Updated Pilot App" }
    }
    assert_redirected_to target_system_url(@target)
    assert_equal "Updated Pilot App", @target.reload.name
  end

  test "destroy removes target and reloads gateway" do
    sign_in_as users(:one)
    slug = @target.slug

    KafkaProducer.stub(:reload_gateway!, true) do
      assert_difference "TargetSystem.count", -1 do
        delete target_system_url(@target)
      end
    end

    assert_redirected_to dashboard_url
    assert_not TargetSystem.exists?(slug: slug)
  end

  test "verify_dns redirects with notice on success" do
    sign_in_as users(:one)
    target = target_systems(:custom)

    DnsVerifier.stub(:verify!, true) do
      post verify_dns_target_system_url(target)
    end

    assert_redirected_to target_system_url(target)
    assert_equal "DNS verification succeeded.", flash[:notice]
  end

  test "verify_dns redirects with alert on failure" do
    sign_in_as users(:one)
    target = target_systems(:custom)

    DnsVerifier.stub(:verify!, false) do
      post verify_dns_target_system_url(target)
    end

    assert_redirected_to target_system_url(target)
    assert_equal "DNS verification failed. Check TXT record and try again.", flash[:alert]
  end

  test "download_access_report sends plaintext file" do
    sign_in_as users(:one)
    get download_access_report_target_system_url(@target)
    assert_response :success
    assert_equal "text/plain", response.media_type
    assert_match "Disable bot protection", response.body
  end

  test "download_access_report redirects when report missing" do
    sign_in_as users(:other)
    target = target_systems(:other_owner)
    get download_access_report_target_system_url(target)
    assert_redirected_to target_system_url(target)
  end
end

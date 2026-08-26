# frozen_string_literal: true

require "test_helper"

class Internal::DiscoveryConfigsControllerTest < ActionDispatch::IntegrationTest
  setup do
    @run = discovery_runs(:one)
  end

  test "show requires internal token" do
    get internal_discovery_run_config_url(id: @run.id)
    assert_response :unauthorized
  end

  test "show returns decrypted target login fields" do
    get internal_discovery_run_config_url(id: @run.id), headers: internal_headers
    assert_response :success

    body = JSON.parse(response.body)
    assert_equal @run.id, body["discovery_run_id"]
    assert_equal @run.target_system.slug, body["slug"]
    assert_equal @run.target_system.target_login_email, body["target_login_email"]
    assert_equal @run.target_system.target_login_password, body["target_login_password"]
    assert_equal @run.target_system.target_login_url, body["target_login_url"]
  end
end

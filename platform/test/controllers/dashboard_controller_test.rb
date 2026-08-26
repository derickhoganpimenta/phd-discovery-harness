# frozen_string_literal: true

require "test_helper"

class DashboardControllerTest < ActionDispatch::IntegrationTest
  test "requires login" do
    get dashboard_url
    assert_redirected_to new_session_url
  end

  test "shows owned targets for regular user" do
    sign_in_as users(:one)
    get dashboard_url
    assert_response :success
    assert_match target_systems(:one).name, response.body
    assert_no_match target_systems(:other_owner).name, response.body
  end

  test "shows all targets for admin" do
    sign_in_as users(:admin)
    get dashboard_url
    assert_response :success
    assert_match target_systems(:one).name, response.body
    assert_match target_systems(:other_owner).name, response.body
  end
end

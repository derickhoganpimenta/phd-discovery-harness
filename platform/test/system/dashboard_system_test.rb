# frozen_string_literal: true

require "test_helper"

class DashboardSystemTest < ActionDispatch::SystemTestCase
  test "dashboard shows empty state for user without targets" do
    users(:other).target_systems.destroy_all
    sign_in_via_ui users(:other)

    assert_text "No target systems yet"
    assert_link "Register target"
  end

  test "dashboard lists target status badges" do
    sign_in_via_ui users(:one)

    assert_text target_systems(:one).name
    assert_text target_systems(:one).status
  end

  test "admin dashboard shows targets from all owners" do
    sign_in_via_ui users(:admin)

    assert_text target_systems(:one).name
    assert_text target_systems(:other_owner).name
    assert_text users(:one).email
  end
end

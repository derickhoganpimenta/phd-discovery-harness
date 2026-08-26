# frozen_string_literal: true

require "test_helper"

class TargetSystemsSystemTest < ActionDispatch::SystemTestCase
  test "target show page displays discovery details" do
    sign_in_via_ui users(:one)
    visit target_system_url(target_systems(:one))

    assert_text target_systems(:one).name
    assert_text target_systems(:one).slug
    assert_text target_systems(:one).normalized_url
  end

  test "target edit page updates name" do
    sign_in_via_ui users(:one)
    target = target_systems(:one)

    visit edit_target_system_url(target)
    fill_in "Name", with: "Renamed Pilot"
    click_button "Save"

    assert_text "Renamed Pilot"
  end
end

# frozen_string_literal: true

require "test_helper"

class AuthenticationFlowTest < ActionDispatch::SystemTestCase
  test "visitor can register sign in and register a target" do
    visit root_url
    assert_current_path new_session_url

    click_link "Create an account"
    fill_in "Name", with: "Flow User"
    fill_in "Email", with: "flow@example.com"
    fill_in "Password", with: "password123"
    fill_in "Password confirmation", with: "password123"
    click_button "Sign Up"

    assert_text "Dashboard"
    click_link "Register target"

    fill_in "Name", with: "Flow Target"
    fill_in "Target URL", with: "http://localhost:3012"
    click_button "Register target"

    assert_text "Flow Target"
    assert_text "localhost"
  end

  test "signed in user sees dashboard targets and can sign out" do
    sign_in_via_ui users(:one)

    assert_text target_systems(:one).name
    click_button "Sign out"
    assert_text "Sign in"
  end
end

# frozen_string_literal: true

require "test_helper"

class LayoutSystemTest < ActionDispatch::SystemTestCase
  test "application layout renders navigation when signed in" do
    sign_in_via_ui users(:one)

    assert_text "PhD Discovery Harness"
    assert_text users(:one).email
    assert_button "Sign out"
  end

  test "auth pages use centered card layout" do
    visit new_session_url

    assert_text "Sign in"
    assert_no_text "PhD Discovery Harness", count: 2
  end
end

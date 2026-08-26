# frozen_string_literal: true

require "test_helper"

class RegistrationsControllerTest < ActionDispatch::IntegrationTest
  test "new renders registration form" do
    get new_registration_url
    assert_response :success
    assert_select "h1", "Create account"
  end

  test "create registers and signs in user" do
    assert_difference "User.count", 1 do
      post registration_url, params: {
        user: {
          name: "Fresh User",
          email: "fresh@example.com",
          password: "password123",
          password_confirmation: "password123"
        }
      }
    end

    assert_redirected_to dashboard_url
    assert_equal "fresh@example.com", User.last.email
  end

  test "create renders errors for invalid user" do
    assert_no_difference "User.count" do
      post registration_url, params: {
        user: {
          name: "",
          email: "bad",
          password: "short",
          password_confirmation: "other"
        }
      }
    end

    assert_response :unprocessable_entity
  end
end

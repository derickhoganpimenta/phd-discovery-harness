# frozen_string_literal: true

require "test_helper"

class SessionsControllerTest < ActionDispatch::IntegrationTest
  test "new renders sign in form" do
    get new_session_url
    assert_response :success
    assert_select "h1", "Sign in"
  end

  test "create signs in with valid credentials" do
    post session_url, params: { email: users(:one).email, password: AuthenticationTestHelper::TEST_PASSWORD }
    assert_redirected_to dashboard_url
    follow_redirect!
    assert_match users(:one).email, response.body
  end

  test "create rejects invalid credentials" do
    post session_url, params: { email: users(:one).email, password: "wrong-password" }
    assert_response :unprocessable_entity
    assert_select ".alert", /Invalid email or password/
  end

  test "destroy signs out" do
    sign_in_as users(:one)
    delete session_url
    assert_redirected_to new_session_url
  end
end

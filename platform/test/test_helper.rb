ENV["RAILS_ENV"] ||= "test"
require_relative "../config/environment"
require "rails/test_help"
require "minitest/mock"
require "capybara/rails"
require "capybara/minitest"

module ActiveSupport
  class TestCase
    parallelize(workers: :number_of_processors)

    fixtures :all

    setup do
      @original_internal_token = ENV["INTERNAL_API_TOKEN"]
      ENV["INTERNAL_API_TOKEN"] = "test-internal-token"
    end

    teardown do
      ENV["INTERNAL_API_TOKEN"] = @original_internal_token
    end
  end
end

module AuthenticationTestHelper
  TEST_PASSWORD = "password123"

  def sign_in_as(user)
    post session_url, params: { email: user.email, password: TEST_PASSWORD }
    assert_redirected_to dashboard_url
    follow_redirect!
  end
end

class ActionDispatch::IntegrationTest
  include AuthenticationTestHelper

  def internal_headers
    { "X-Internal-Token" => ENV.fetch("INTERNAL_API_TOKEN", "test-internal-token") }
  end
end

class ActionDispatch::SystemTestCase
  driven_by :rack_test

  include AuthenticationTestHelper
  include Capybara::Minitest::Assertions

  def sign_in_via_ui(user)
    visit new_session_url
    fill_in "Email", with: user.email
    fill_in "Password", with: AuthenticationTestHelper::TEST_PASSWORD
    click_button "Sign In"
    assert_text "Dashboard"
  end
end

# frozen_string_literal: true

require "test_helper"

class AgentSettingsTest < ActiveSupport::TestCase
  test "user gets default agent settings on create" do
    user = User.create!(name: "Agent User", email: "agent-#{SecureRandom.hex(4)}@example.com", password: "password123", password_confirmation: "password123")
    assert user.agent_settings
    assert_equal "gpt-4o-mini", user.agent_settings.llm_model
  end

  test "encrypts llm api key" do
    user = users(:one)
    settings = user.agent_settings || user.create_agent_settings!
    settings.update!(llm_api_key: "sk-secret-test-key")
    settings.reload
    assert settings.llm_configured?
    assert_not_equal "sk-secret-test-key", settings.llm_api_key_before_type_cast
  end
end

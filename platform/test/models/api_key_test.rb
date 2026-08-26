# frozen_string_literal: true

require "test_helper"

class ApiKeyTest < ActiveSupport::TestCase
  test "generate_for! creates key and returns raw token once" do
    raw = ApiKey.generate_for!(
      user: users(:one),
      target_system: target_systems(:one),
      name: "CI Key"
    )

    assert raw.present?
    key = ApiKey.authenticate(raw)
    assert key
    assert_equal "CI Key", key.name
    assert_equal raw.first(8), key.token_prefix
  end

  test "authenticate finds active key" do
    key = api_keys(:active)
    raw = "raw-test-token-1234567890abcdef"
    assert_equal key, ApiKey.authenticate(raw)
  end

  test "authenticate ignores revoked keys" do
    assert_nil ApiKey.authenticate("revoked-token")
  end

  test "revoke! marks key inactive" do
    key = api_keys(:active)
    key.revoke!
    assert key.revoked_at.present?
    assert_nil ApiKey.authenticate("raw-test-token-1234567890abcdef")
  end
end

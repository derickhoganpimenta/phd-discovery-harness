# frozen_string_literal: true

require "test_helper"

class ApiKeysControllerTest < ActionDispatch::IntegrationTest
  setup do
    @target = target_systems(:restricted)
  end

  test "create generates api key" do
    sign_in_as users(:one)

    assert_difference "@target.api_keys.count", 1 do
      post target_system_api_keys_url(target_system_slug: @target.slug), params: { name: "Deploy Key" }
    end

    assert_redirected_to target_system_url(@target)
    assert_match "API key created", flash[:notice]
  end

  test "destroy revokes api key" do
    sign_in_as users(:one)
    key = api_keys(:active)

    delete target_system_api_key_url(target_system_slug: @target.slug, id: key.id)
    assert_redirected_to target_system_url(@target)
    assert key.reload.revoked_at.present?
  end

  test "denies non-owner" do
    sign_in_as users(:other)
    post target_system_api_keys_url(target_system_slug: @target.slug)
    assert_redirected_to dashboard_url
  end
end

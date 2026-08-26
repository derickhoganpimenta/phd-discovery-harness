# frozen_string_literal: true

require "test_helper"

class Internal::TargetsControllerTest < ActionDispatch::IntegrationTest
  setup do
    @target = target_systems(:one)
  end

  test "index requires internal token" do
    get internal_targets_url
    assert_response :unauthorized
  end

  test "index returns ready targets" do
    get internal_targets_url, headers: internal_headers
    assert_response :success

    body = JSON.parse(response.body)
    slugs = body.map { |entry| entry["slug"] }
    assert_includes slugs, @target.slug
    assert_not_includes slugs, target_systems(:custom).slug
  end

  test "show returns target payload" do
    get internal_target_url(slug: @target.slug), headers: internal_headers
    assert_response :success

    body = JSON.parse(response.body)
    assert_equal @target.slug, body["slug"]
    assert_equal @target.normalized_url, body["normalized_url"]
    assert_equal @target.target_login_email, body["target_login_email"]
    assert body["openapi_spec"].present?
  end

  test "show requires internal token" do
    get internal_target_url(slug: @target.slug)
    assert_response :unauthorized
  end
end

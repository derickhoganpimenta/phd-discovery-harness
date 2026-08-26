# frozen_string_literal: true

require "test_helper"

class Internal::EvaluationsControllerTest < ActionDispatch::IntegrationTest
  setup do
    @target = target_systems(:one)
  end

  test "create runs evaluation and returns metrics" do
    post internal_evaluate_target_url(slug: @target.slug), headers: internal_headers
    assert_response :success

    body = JSON.parse(response.body)
    assert body["id"].present?
    assert body["metrics"].present?
    assert_match "Entity F1", body["summary"]
  end

  test "create returns 422 when no discovery run" do
    target = target_systems(:custom)
    target.discovery_runs.destroy_all

    post internal_evaluate_target_url(slug: target.slug), headers: internal_headers
    assert_response :unprocessable_entity
    assert_equal "No discovery run", JSON.parse(response.body)["error"]
  end

  test "create requires internal token" do
    post internal_evaluate_target_url(slug: @target.slug)
    assert_response :unauthorized
  end
end

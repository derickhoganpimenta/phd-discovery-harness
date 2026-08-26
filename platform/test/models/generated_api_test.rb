# frozen_string_literal: true

require "test_helper"

class GeneratedApiTest < ActiveSupport::TestCase
  test "publish! sets published_at" do
    api = GeneratedApi.create!(
      target_system: target_systems(:custom),
      discovery_run: discovery_runs(:running),
      openapi_spec: { "openapi" => "3.0.0" },
      runtime_manifest: {}
    )

    assert_nil api.published_at
    api.publish!
    assert api.published_at.present?
  end
end

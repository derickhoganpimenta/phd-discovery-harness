# frozen_string_literal: true

require "test_helper"

class ApiAuthSpecTest < ActiveSupport::TestCase
  test "injects session endpoint and security schemes" do
    openapi = {
      "paths" => {
        "/pilot-app/v1/members" => {
          "get" => { "summary" => "member.list" }
        }
      }
    }

    ApiAuthSpec.inject_gateway_auth(
      slug: "pilot-app",
      openapi: openapi,
      requires_platform_key: true,
      target_requires_login: true
    )

    session = openapi.dig("paths", "/pilot-app/v1/session", "post")
    assert_equal "create_session", session["operationId"]
    assert openapi.dig("components", "securitySchemes", "TargetSession").present?
    assert openapi.dig("components", "securitySchemes", "PlatformApiKey").present?
    assert_equal [ { "TargetSession" => [], "PlatformApiKey" => [] } ], openapi.dig("paths", "/pilot-app/v1/members", "get", "security")
  end
end

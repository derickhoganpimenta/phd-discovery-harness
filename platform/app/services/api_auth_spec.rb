# frozen_string_literal: true

module ApiAuthSpec
  TARGET_SESSION_SCHEME = "TargetSession"
  PLATFORM_API_KEY_SCHEME = "PlatformApiKey"

  module_function

  def security_schemes
    {
      TARGET_SESSION_SCHEME => {
        "type" => "http",
        "scheme" => "bearer",
        "bearerFormat" => "target_session",
        "description" => "Target session token returned by POST /{slug}/v1/session. " \
                           "Use the email and password of a user on the target system."
      },
      PLATFORM_API_KEY_SCHEME => {
        "type" => "apiKey",
        "in" => "header",
        "name" => "X-Platform-Api-Key",
        "description" => "Platform API key. Required when the target access mode is restricted."
      }
    }
  end

  def session_path(slug)
    "/#{slug}/v1/session"
  end

  def inject_gateway_auth(slug:, openapi:, requires_platform_key: false, target_requires_login: false)
    paths = openapi["paths"] ||= {}
    session = session_path(slug)

    session_security = requires_platform_key ? [ { PLATFORM_API_KEY_SCHEME => [] } ] : []
    paths[session] = {
      "post" => {
        "operationId" => "create_session",
        "summary" => "Authenticate with target system credentials",
        "description" => "Exchange target-system login credentials for a session token. " \
                         "Use that token as Authorization: Bearer <token> on all other endpoints. " \
                         "For public targets, call with an empty body to obtain an anonymous session.",
        "tags" => [ "Authentication" ],
        "security" => session_security,
        "requestBody" => {
          "required" => target_requires_login,
          "content" => {
            "application/json" => {
              "schema" => {
                "type" => "object",
                "properties" => {
                  "email" => { "type" => "string", "format" => "email" },
                  "password" => { "type" => "string", "format" => "password" }
                }
              }
            }
          }
        },
        "responses" => {
          "200" => {
            "description" => "Session created",
            "content" => {
              "application/json" => {
                "schema" => {
                  "type" => "object",
                  "properties" => {
                    "token" => { "type" => "string" },
                    "type" => { "type" => "string", "enum" => [ "target_session" ] }
                  },
                  "required" => %w[token type]
                }
              }
            }
          },
          "400" => { "description" => "Missing target credentials" },
          "401" => { "description" => "Invalid credentials or missing platform API key" }
        }
      }
    }

    op_security = build_operation_security(requires_platform_key)
    paths.each do |path, methods|
      next if path == session

      methods.each_value do |operation|
        next unless operation.is_a?(Hash)

        operation["security"] = op_security
      end
    end

    openapi["components"] = { "securitySchemes" => security_schemes }
    openapi["tags"] ||= []
    openapi["tags"] << { "name" => "Authentication", "description" => "Target system login" } unless openapi["tags"].any? { |tag| tag["name"] == "Authentication" }
    openapi
  end

  def build_operation_security(requires_platform_key)
    requirement = { TARGET_SESSION_SCHEME => [] }
    requirement[PLATFORM_API_KEY_SCHEME] = [] if requires_platform_key
    [ requirement ]
  end
end

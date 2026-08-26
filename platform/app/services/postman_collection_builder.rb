# frozen_string_literal: true

class PostmanCollectionBuilder
  SCHEMA = "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"

  def self.build(slug:, openapi:, base_url: "http://api.localhost:8080", requires_platform_key: false, target_requires_login: false)
    title = openapi.dig("info", "title") || "Generated API — #{slug}"
    items = [ authentication_folder(slug, base_url, target_requires_login, requires_platform_key) ]

    openapi.fetch("paths", {}).sort.each do |path, methods|
      next if path == ApiAuthSpec.session_path(slug)

      methods.sort.each do |method, operation|
        next if method.start_with?("x-") || method == "parameters"

        request = {
          "method" => method.upcase,
          "header" => authorized_headers(requires_platform_key),
          "url" => build_url(base_url, path),
          "description" => operation["summary"] || operation["operationId"] || path
        }

        query = []
        path_vars = []
        Array(operation["parameters"]).each do |param|
          case param["in"]
          when "query"
            query << {
              "key" => param["name"],
              "value" => "",
              "description" => param["description"].to_s,
              "disabled" => !param["required"]
            }
          when "path"
            path_vars << {
              "key" => param["name"],
              "value" => "1",
              "description" => param["description"].to_s
            }
          end
        end
        request["url"]["query"] = query if query.any?
        request["url"]["variable"] = path_vars if path_vars.any?

        body_schema = operation.dig("requestBody", "content", "application/json", "schema")
        if body_schema
          request["header"] << { "key" => "Content-Type", "value" => "application/json" }
          request["body"] = { "mode" => "raw", "raw" => JSON.pretty_generate(example_from_schema(body_schema)) }
        end

        items << {
          "name" => operation["summary"] || operation["operationId"] || "#{method.upcase} #{path}",
          "request" => request
        }
      end
    end

    {
      "info" => {
        "name" => title,
        "description" => "Postman collection for #{slug}. Run 'Create session' first, then call the data endpoints.",
        "schema" => SCHEMA
      },
      "item" => items,
      "variable" => [
        { "key" => "baseUrl", "value" => base_url },
        { "key" => "targetSessionToken", "value" => "" },
        { "key" => "platformApiKey", "value" => "" }
      ],
      "auth" => {
        "type" => "bearer",
        "bearer" => [ { "key" => "token", "value" => "{{targetSessionToken}}", "type" => "string" } ]
      }
    }
  end

  def self.authentication_folder(slug, base_url, target_requires_login, requires_platform_key)
    path = ApiAuthSpec.session_path(slug)
    body = target_requires_login ? { "email" => "user@example.com", "password" => "secret" } : {}

    headers = [ { "key" => "Content-Type", "value" => "application/json" } ]
    headers << { "key" => "X-Platform-Api-Key", "value" => "{{platformApiKey}}" } if requires_platform_key

    {
      "name" => "Authentication",
      "item" => [
        {
          "name" => "Create session",
          "event" => [
            {
              "listen" => "test",
              "script" => {
                "type" => "text/javascript",
                "exec" => [
                  "const body = pm.response.json();",
                  "pm.collectionVariables.set('targetSessionToken', body.token);",
                  "pm.test('session token received', function () {",
                  "  pm.expect(body.token).to.be.a('string').and.not.empty;",
                  "});"
                ]
              }
            }
          ],
          "request" => {
            "auth" => { "type" => "noauth" },
            "method" => "POST",
            "header" => headers,
            "body" => { "mode" => "raw", "raw" => JSON.pretty_generate(body) },
            "url" => build_url(base_url, path),
            "description" => "Authenticate with credentials from the target system."
          }
        }
      ]
    }
  end

  def self.authorized_headers(requires_platform_key)
    headers = [ { "key" => "Authorization", "value" => "Bearer {{targetSessionToken}}" } ]
    headers << { "key" => "X-Platform-Api-Key", "value" => "{{platformApiKey}}" } if requires_platform_key
    headers
  end

  def self.example_from_schema(schema)
    example = {}
    schema.fetch("properties", {}).each do |name, meta|
      example[name] = case meta["type"]
                      when "integer" then 1
                      when "boolean" then false
                      else
                        if meta["format"] == "email"
                          "user@example.com"
                        elsif meta["format"] == "date-time"
                          "2030-01-15T10:00:00"
                        else
                          name.tr("_", " ").split.map(&:capitalize).join(" ")
                        end
                      end
    end
    example
  end
  private_class_method :example_from_schema

  def self.build_url(base_url, path)
    normalized_base = base_url.chomp("/")
    {
      "raw" => "#{normalized_base}#{path}",
      "host" => [ normalized_base ],
      "path" => path.split("/").reject(&:blank?)
    }
  end
  private_class_method :build_url
end

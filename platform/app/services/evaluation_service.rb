# frozen_string_literal: true

class EvaluationService
  GROUND_TRUTH_PATH = Rails.root.join("config/ground_truth.json")

  class << self
    def run!(target_system:, discovery_run:, ground_truth_path: nil)
      model = discovery_run.operational_model
      raise "No operational model" unless model

      ground_truth = load_ground_truth(ground_truth_path)
      discovered_entities = Array(model.model_json["entities"]).map { |e| e["name"] }.compact
      discovered_raw = Array(model.model_json["operations"]).map { |o| o["name"] }.compact
      aliases = ground_truth.fetch("operation_aliases", {})
      discovered_ops = canonical_operations(discovered_raw, aliases)
      expected_ops = canonical_operations(ground_truth["operations"], aliases)
      discovered_operation_defs = Array(model.model_json["operations"])

      entity_metrics = metrics(ground_truth["entities"], discovered_entities)
      operation_metrics = metrics(expected_ops, discovered_ops)
      parameter_metrics = parameter_metrics_for(discovered_operation_defs, ground_truth)
      transition_metrics = transition_metrics_for(model.model_json["transitions"], ground_truth)
      side_effect_metrics = side_effect_metrics_for(model.model_json, ground_truth, discovery_run)
      semantic_alignment_metrics = semantic_alignment_metrics_for(model.model_json, ground_truth)
      discovery_source = model.model_json["source"] || "heuristic"
      ui_profile = model.model_json["ui_profile"] || target_system.ui_surface_hint

      summary = <<~SUMMARY
        Entity F1: #{entity_metrics[:f1].round(3)}
        Operation F1: #{operation_metrics[:f1].round(3)}
        Parameter P/R: #{parameter_metrics[:precision].round(3)}/#{parameter_metrics[:recall].round(3)}
        Requiredness accuracy: #{parameter_metrics[:requiredness_accuracy].round(3)}
        Type accuracy: #{parameter_metrics[:type_accuracy].round(3)}
        Transition F1: #{transition_metrics[:f1].round(3)}
        Side effects: #{side_effect_metrics[:score].round(3)}
        Discovery source: #{discovery_source}
        UI profile: #{ui_profile}
        Ground truth: #{ground_truth["version"]} (#{ground_truth_path || GROUND_TRUTH_PATH})
      SUMMARY

      EvaluationReport.create!(
        target_system: target_system,
        discovery_run: discovery_run,
        metrics_json: {
          entities: entity_metrics,
          operations: operation_metrics,
          parameters: parameter_metrics,
          transitions: transition_metrics,
          side_effects: side_effect_metrics,
          semantic_alignments: semantic_alignment_metrics,
          discovery_source: discovery_source,
          ui_profile: ui_profile,
          ground_truth_version: ground_truth["version"],
          discovered_entities: discovered_entities,
          discovered_operations: discovered_ops
        },
        summary: summary
      )
    end

    def load_ground_truth(path = nil)
      file = path.presence || GROUND_TRUTH_PATH
      JSON.parse(File.read(file))
    rescue Errno::ENOENT
      {
        "version" => "built-in",
        "entities" => GROUND_TRUTH_ENTITIES,
        "operations" => GROUND_TRUTH_OPERATIONS,
        "operation_aliases" => { "member.search" => "member.list" },
        "parameters" => {},
        "transitions" => [],
        "side_effects" => []
      }
    end

    def canonical_operations(ops, aliases)
      ops.map { |op| aliases[op] || op }.uniq
    end

    def normalize_operations(discovered, ground_truth)
      canonical_operations(discovered, ground_truth.fetch("operation_aliases", {}))
    end

    def metrics(expected, discovered)
      expected_set = expected.map(&:downcase).to_set
      discovered_set = discovered.map(&:downcase).to_set
      tp = (expected_set & discovered_set).size
      precision = discovered_set.empty? ? 0.0 : tp.to_f / discovered_set.size
      recall = expected_set.empty? ? 0.0 : tp.to_f / expected_set.size
      f1 = precision + recall == 0 ? 0.0 : 2 * precision * recall / (precision + recall)
      { precision: precision, recall: recall, f1: f1, true_positives: tp }
    end

    def parameter_metrics_for(operations, ground_truth)
      expected_params = ground_truth.fetch("parameters", {})
      return empty_parameter_metrics if expected_params.empty?

      inferred_by_op = {}
      operations.each do |op|
        names = Array(op["parameters"]).map { |p| p["name"] }
        if op["requestBody"]
          schema = op.dig("requestBody", "content", "application/json", "schema") || {}
          names += Array(schema["properties"]).map(&:to_s)
        end
        inferred_by_op[op["name"]] = names.uniq
      end

      expected_flat = expected_params.flat_map { |op, params| params.map { |p| [ op, p["name"] ] } }
      inferred_flat = inferred_by_op.flat_map { |op, names| names.map { |n| [ op, n ] } }

      expected_set = expected_flat.map { |op, name| "#{op}:#{name}" }.to_set
      inferred_set = inferred_flat.map { |op, name| "#{op}:#{name}" }.to_set
      tp = (expected_set & inferred_set).size
      precision = inferred_set.empty? ? 0.0 : tp.to_f / inferred_set.size
      recall = expected_set.empty? ? 0.0 : tp.to_f / expected_set.size

      required_expected = expected_params.sum { |_, params| params.count { |p| p["required"] } }
      required_hits = count_required_matches(operations, expected_params)
      requiredness_accuracy = required_expected.zero? ? 0.0 : required_hits.to_f / required_expected

      type_expected = expected_params.values.flatten.size
      type_hits = count_type_matches(operations, expected_params)
      type_accuracy = type_expected.zero? ? 0.0 : type_hits.to_f / type_expected

      pagination_ops = operations.select { |op| op["method"] == "GET" && op["name"].to_s.end_with?(".list") }
      pagination_inferred = pagination_ops.flat_map { |op| Array(op["parameters"]).map { |p| p["name"] } }.uniq
      pagination_hits = %w[page per_page].count { |name| pagination_inferred.include?(name) }

      {
        precision: precision,
        recall: recall,
        coverage: recall,
        requiredness_accuracy: requiredness_accuracy,
        type_accuracy: type_accuracy,
        inferred: inferred_set.to_a,
        expected: expected_set.to_a,
        pagination: {
          coverage: pagination_hits.to_f / 2,
          inferred: pagination_inferred
        }
      }
    end

    def transition_metrics_for(discovered_transitions, ground_truth)
      expected = Array(ground_truth["transitions"]).map { |t| transition_key(t) }
      discovered = Array(discovered_transitions).select { |t| t["entity"] }.map { |t| transition_key(t) }
      return { precision: 0.0, recall: 0.0, f1: 0.0, true_positives: 0 } if expected.empty?

      expected_set = expected.to_set
      discovered_set = discovered.to_set
      tp = (expected_set & discovered_set).size
      precision = discovered_set.empty? ? 0.0 : tp.to_f / discovered_set.size
      recall = expected_set.empty? ? 0.0 : tp.to_f / expected_set.size
      f1 = precision + recall == 0 ? 0.0 : 2 * precision * recall / (precision + recall)
      { precision: precision, recall: recall, f1: f1, true_positives: tp }
    end

    def semantic_alignment_metrics_for(model_json, ground_truth)
      alignment_run = model_json["semantic_alignment_run"] || { "status" => "disabled" }
      discovered = Array(model_json["semantic_alignments"])
      expected = Array(ground_truth["semantic_alignments"])
      return { status: alignment_run["status"], expected: expected.size, discovered: discovered.size,
               evaluated: false, reason: "ground_truth.semantic_alignments is empty" } if expected.empty?

      key = lambda do |alignment|
        source = alignment["source"] || {}
        target = alignment["target_expression"] || {}
        [source["type"], source["id"], alignment["relation"], target["operator"], Array(target["terms"]).sort]
      end
      expected_keys = expected.map(&key).to_set
      discovered_keys = discovered.select { |item| item.dig("validation", "valid") == true }.map(&key).to_set
      tp = (expected_keys & discovered_keys).size
      precision = discovered_keys.empty? ? 0.0 : tp.to_f / discovered_keys.size
      recall = expected_keys.empty? ? 0.0 : tp.to_f / expected_keys.size
      f1 = precision + recall == 0 ? 0.0 : 2 * precision * recall / (precision + recall)
      { status: alignment_run["status"], expected: expected_keys.size, discovered: discovered_keys.size,
        precision: precision, recall: recall, f1: f1, true_positives: tp, evaluated: true }
    end

    def side_effect_metrics_for(model_json, ground_truth, discovery_run)
      expectations = Array(ground_truth["side_effects"])
      return { score: 1.0, checked: 0, matched: 0 } if expectations.empty?

      discovered_ops = Array(model_json["operations"]).map { |o| o["name"] }.compact
      trigger_present = expectations.count do |exp|
        discovered_ops.include?(exp["trigger"]) || discovered_ops.include?(exp.dig("expect"))
      end
      observations = discovery_run.observations
      side_effect_obs = observations.any? do |obs|
        Array(obs.state_json.dig("result", "side_effects")).any? { |s| s["present"] }
      end

      matched = side_effect_obs ? expectations.size : trigger_present
      score = expectations.empty? ? 1.0 : matched.to_f / expectations.size
      { score: score, checked: expectations.size, matched: matched, observed: side_effect_obs }
    end

    def semantic_match?(discovered_name, expected_name, aliases)
      return true if discovered_name.downcase == expected_name.downcase
      return true if aliases[expected_name] == discovered_name
      return true if aliases[discovered_name] == expected_name

      d = discovered_name.downcase.gsub(/[._-]/, "")
      e = expected_name.downcase.gsub(/[._-]/, "")
      d.include?(e) || e.include?(d)
    end

    private

    GROUND_TRUTH_ENTITIES = %w[
      User Member MembershipPlan Membership ClassSession Enrollment NotificationLog
    ].freeze

    GROUND_TRUTH_OPERATIONS = %w[
      member.list member.search member.view member.create member.update
      membership.view membership.suspend membership.reactivate membership.cancel
      class_session.list class_session.view class_session.create class_session.update class_session.cancel
      enrollment.create enrollment.cancel notification_log.list
    ].freeze

    def transition_key(transition)
      [ transition["entity"], transition["from"], transition["action"], transition["to"] ].map(&:to_s).join("|").downcase
    end

    def empty_parameter_metrics
      {
        precision: 0.0,
        recall: 0.0,
        coverage: 0.0,
        requiredness_accuracy: 0.0,
        type_accuracy: 0.0,
        inferred: [],
        expected: []
      }
    end

    def count_required_matches(operations, expected_params)
      hits = 0
      operations.each do |op|
        expected = expected_params[op["name"]] || next
        schema = op.dig("requestBody", "content", "application/json", "schema") || {}
        required = Array(schema["required"]).map(&:to_s)
        expected.each do |param|
          hits += 1 if param["required"] && required.include?(param["name"])
        end
      end
      hits
    end

    def count_type_matches(operations, expected_params)
      hits = 0
      operations.each do |op|
        expected = expected_params[op["name"]] || next
        schema = op.dig("requestBody", "content", "application/json", "schema") || {}
        properties = schema["properties"] || {}
        query_params = Array(op["parameters"]).index_by { |p| p["name"] }
        expected.each do |param|
          name = param["name"]
          inferred_type = properties.dig(name, "type") || query_params.dig(name, "schema", "type")
          hits += 1 if inferred_type == param["type"]
        end
      end
      hits
    end
  end
end

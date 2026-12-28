import Foundation
import FoundationModels
@main struct Reader {
 static func main() async throws {
   guard SystemLanguageModel.default.isAvailable else { print(SystemLanguageModel.default.availability); return }
   if CommandLine.arguments.count==1 {print("available"); return}
   let prompt = try String(contentsOfFile: CommandLine.arguments[1], encoding:.utf8)
   let session = LanguageModelSession()
   let response = try await session.respond(to:prompt,options:GenerationOptions(sampling:.greedy))
   print(response.content)
 }
}

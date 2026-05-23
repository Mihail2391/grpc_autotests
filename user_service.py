from concurrent import futures
import time

import grpc

import user_pb2
import user_pb2_grpc


class UserService(user_pb2_grpc.UserServiceServicer):
    def __init__(self):
        self.users = {
            1: user_pb2.UserResponse(
                id=1,
                name="Mikhail",
                email="mikhail@example.com"
            )
        }
        self.next_id = 2

    def CreateUser(self, request, context):
        if request.name == "":
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Name cannot be empty"
            )

        user = user_pb2.UserResponse(
            id=self.next_id,
            name=request.name,
            email=request.email
        )

        self.users[self.next_id] = user
        self.next_id += 1

        return user

    def GetUser(self, request, context):
        if request.id not in self.users:
            context.abort(
                grpc.StatusCode.NOT_FOUND,
                "User not found"
            )

        return self.users[request.id]

    def UpdateUser(self, request, context):
        if request.id not in self.users:
            context.abort(
                grpc.StatusCode.NOT_FOUND,
                "User not found"
            )

        if request.name == "":
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Name cannot be empty"
            )

        updated_user = user_pb2.UserResponse(
            id=request.id,
            name=request.name,
            email=request.email
        )

        self.users[request.id] = updated_user

        return updated_user

    def DeleteUser(self, request, context):
        if request.id not in self.users:
            context.abort(
                grpc.StatusCode.NOT_FOUND,
                "User not found"
            )

        del self.users[request.id]

        return user_pb2.DeleteUserResponse(success=True)

    def ListUsers(self, request, context):
        return user_pb2.UserListResponse(
            users=list(self.users.values())
        )

    def StreamUsers(self, request, context):
        for user in self.users.values():
            yield user

    def CheckAuth(self, request, context):
        if request.token != "secret-token":
            context.abort(
                grpc.StatusCode.UNAUTHENTICATED,
                "Invalid token"
            )

        return user_pb2.AuthResponse(success=True)

    def SlowMethod(self, request, context):
        time.sleep(2)

        return user_pb2.UserResponse(
            id=999,
            name="Slow User",
            email="slow@example.com"
        )


def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))

    user_pb2_grpc.add_UserServiceServicer_to_server(
        UserService(),
        server
    )

    server.add_insecure_port("[::]:50051")
    server.start()

    print("gRPC server started on port 50051")

    server.wait_for_termination()


if __name__ == "__main__":
    serve()